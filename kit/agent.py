"""On-device study decisions. Only the active exercise lives in memory."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from time import monotonic
import re

from kit.bank import bank
from kit.commands.budget import minutes
from kit.commands.deadlines import due
from kit.commands.review import schedule
from kit.commands.subjects import SUBJECTS
from kit.commands.today import plan
from kit.grading import grade, normalize
from kit.history import history, independent, record
from kit.variations import add_seen


ALIASES = {
    "oral": ("面接", "口述", "研究計画", "志望理由"),
    "code": ("実装", "コード", "コーディング"),
    "english": ("英語", "英会話", "英単語", "toeic", "toefl", "英文"),
    "linear": ("線形", "行列"),
    "analysis": ("解析", "微積", "積分", "微分"),
    "prob": ("確率", "統計"),
    "logic": ("論理", "離散"),
    "trace": ("プログラミング", "再帰"),
    "algo": ("アルゴリズム", "計算量"),
    "systems": ("ネットワーク", "計算機", "os"),
    "risk": ("リスク", "レジリエンス"),
}


@dataclass(frozen=True)
class Request:
    focus: str | None = None
    limit: int | None = None
    review: bool = False
    risk_interview: bool = False
    one: bool = False
    math: bool = False


def interpret(message):
    text = normalize(message)
    match = re.search(r"(\d+)\s*分", text)
    focus = next((s for s, words in ALIASES.items()
                  if any(w in text for w in (s, *words))), None)
    quick = any(x in text for x in ("疲れ", "しんどい", "少し", "短く", "軽く"))
    limit = int(match[1]) if match else 5 if quick else None
    if limit is not None and not 1 <= limit <= 1440:
        raise ValueError("1〜1440分で指定してください。")
    review = any(w in text for w in ("復習", "解き直", "間違"))
    one = "1問" in text or "一問" in text
    math = "数学" in text and not focus
    if not (match or focus or quick or review or one or math
            or any(w in text for w in ("今日", "おまかせ", "おすすめ", "勉強", "始め"))):
        raise ValueError("「英語を10分」「数学を1問」「復習」「疲れた」のように教えてください。")
    return Request(focus, limit, review, focus == "oral" and "リスク" in text, one, math)


def overview(db, day):
    rows = history(db)
    done = [r for r in rows if r["day"] == str(day)]
    spent = sum(max(1, (r["seconds"]+59)//60) for r in done)
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pair_log'").fetchone():
        spent += db.execute("SELECT COALESCE(SUM(MAX(1,(seconds+59)/60)),0) FROM pair_log WHERE day=?",
                            (str(day),)).fetchone()[0]
    deadlines = [(r["day"], r["title"]) for r in due(db)
                 if r["day"] <= str(day + timedelta(days=7))]
    recent = [r for r in rows if str(day-timedelta(days=6)) <= r["day"] <= str(day)]
    weak = Counter(r["subject"] for r in recent if not independent(r))
    dates = schedule(rows)
    keys = add_seen(bank(), rows)
    return dict(count=len(done), passed=sum(map(independent, done)), spent=spent,
                left=max(0, minutes(db, day)-spent), deadlines=deadlines,
                reviews=sum(k in keys and d <= day for k, d in dates.items()),
                weak=weak.most_common(1)[0][0] if weak else None)


class Session:
    exam = False
    def __init__(self, db, request, day=None):
        self.day = day or date.today()
        self.request = request
        left = overview(db, self.day)["left"]
        extra = request.focus or request.review or request.math or request.one
        self.limit = request.limit if request.limit is not None else max(15, left) if extra else left
        self.start = monotonic()
        self.tried = set()
        self.finished = set()
        self.total = self.passed = self.estimated = 0
        self.current = None

    @property
    def remaining(self):
        return max(0, self.limit - max(int((monotonic()-self.start)/60), self.estimated))

    def choices(self, db):
        req = self.request
        if self.total and req.one:
            return []
        if req.review:
            rows = history(db)
            dates = schedule(rows)
            items = add_seen(bank(), rows)
            options = [(items[k], "復習日 " + str(dates[k])) for k in sorted(dates, key=dates.get)
                       if dates[k] <= self.day and k in items and k not in self.tried
                       and items[k].mins <= self.remaining
                       and (not req.focus or items[k].subject == req.focus)]
        elif req.math:
            options = []
            for s in ("linear", "analysis", "prob"):
                options.extend(plan(db, self.day, self.remaining, self.tried, s)[:1])
            counts = Counter(r["subject"] for r in history(db))
            options.sort(key=lambda pair: counts[pair[0].subject])
        else:
            options = plan(db, self.day, self.remaining, self.tried, req.focus)
        if req.risk_interview:
            risk = {"oral5", "oral6", "oral9", "oral10", "oral11", "oral12", "oral13", "oral14"}
            if not req.review:
                dates = schedule(history(db))
                items = bank()
                options = [(items[key], "リスクの面接") for key in sorted(risk, key=lambda k: int(k[4:]))
                           if key not in self.tried and items[key].mins <= self.remaining
                           and dates.get(key, self.day) <= self.day]
                options.sort(key=lambda pair: dates.get(pair[0].id, date.max))
            else:
                options = [pair for pair in options if pair[0].id in risk]
        if req.math:
            options = [pair for pair in options if pair[0].subject in ("linear", "analysis", "prob")]
        return options

    def advance(self, db):
        choices = self.choices(db)
        self.current = None
        if choices:
            self.current, self.reason = choices[0]
            self.tried.add(self.current.id)
            self.started = monotonic()
            self.opened = self.started
            self.spoken = None
            self.helped = False
            self.confidence = ""
            self.replays = 0
        return self.current

    def save_attempt(self, db, q, ok, elapsed, mode):
        return record(db, q, ok, self.helped, elapsed, mode, self.day)

    def finish(self, db, answer=None, *, rating=None, mode="desktop"):
        q = self.current
        if q is None:
            raise ValueError("採点する問題がありません。")
        if rating is None:
            if not answer or not answer.strip() or q.answers[0] == "@self":
                raise ValueError("解答または自己評価を入力してください。")
            ok = grade(q, answer)
        else:
            ok = bool(rating)
        end = self.submitted if self.exam else self.spoken if self.spoken is not None else monotonic()
        self.elapsed = round(end - self.opened, 6)
        if self.exam:
            ok = ok and self.elapsed <= self.limit*60
        elapsed = end-self.started
        if self.exam:
            from math import ceil
            elapsed = ceil(round(elapsed, 6))
        self.attempt = self.save_attempt(db, q, ok, elapsed, mode)
        from kit.training.confidence import save
        save(db, self.attempt, self.confidence)
        if self.replays:
            db.execute("CREATE TABLE IF NOT EXISTS audio_plays(attempt INTEGER PRIMARY KEY, plays INTEGER)")
            db.execute("INSERT INTO audio_plays VALUES(?,?)", (self.attempt, self.replays))
        self.current = None
        self.finished.add(self.attempt)
        self.total += 1
        self.estimated += q.mins
        self.passed += int(ok and not self.helped)
        return ok, schedule(history(db))[q.id]
