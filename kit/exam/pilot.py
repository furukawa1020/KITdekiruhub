"""Decide the next entrance-exam action from the local attempt log."""
from collections import defaultdict
from datetime import date
from dataclasses import dataclass

from kit.training.session import Single
from kit.commands.review import schedule
from kit.history import history, independent
from . import TOPICS, parse, question
from .plan import Pick, attempts, fresh
from .timed import views


@dataclass(frozen=True)
class Goal:
    minutes: int = 10
    subject: str = ""
    kind: str = "auto"

    def __post_init__(self):
        if self.kind not in ("auto", "review", "new"):
            raise ValueError("出題方法を確認してください。")
        if self.subject and self.subject not in {t.subject for t in TOPICS.values()}:
            raise ValueError("数値演習の科目を選んでください。")
        if type(self.minutes) is not int or not 1 <= self.minutes <= 1440:
            raise ValueError("空き時間は1〜1440分で指定してください。")


def available(db, day, goal):
    from kit.agent import overview
    return min(overview(db, day)["left"], goal.minutes)


def shares(db, day):
    from kit.commands.targets import active, targets
    from kit.priority import priority
    if targets(db) and not active(db):
        return {}
    weights = priority(db, day)
    subjects = {t.subject for t in TOPICS.values()}
    total = sum(v for k, v in weights.items() if k in subjects)
    return {k: v/total for k, v in weights.items() if k in subjects and v}


def reviews(rows, day, confidence=None):
    groups = defaultdict(list)
    for row in rows:
        groups[row["qid"]].append(row)
    result = defaultdict(list)
    for qid, due in schedule(rows).items():
        if due > day:
            continue
        group = groups[qid]
        last = group[-1]
        reason = "定期復習" if independent(last) else "支援あり" if last["ok"] else "前回の誤答"
        rank = 2 if independent(last) else 1
        if independent(last) and any(not independent(r) and r["day"] == last["day"] for r in group):
            reason, rank = "同日の解き直しを再確認", 1
        days = len({r["day"] for r in group if not independent(r)})
        if rank == 1 and days > 1:
            reason += f"（失点 {days}日）"
        certain = not last["ok"] and confidence and confidence.get(last["id"]) == "自信あり"
        if certain:
            reason = "自信ありで誤答　" + reason
        result[parse(qid)[0]].append(((rank, not certain, -days if rank == 1 else 0, due, qid), Pick(qid, f"{reason}　復習日 {due}")))
    return result


def holds(db, day):
    db.execute("""CREATE TABLE IF NOT EXISTS agent_holds(
        day TEXT, topic TEXT, PRIMARY KEY(day,topic))""")
    return {r[0] for r in db.execute("SELECT topic FROM agent_holds WHERE day=?", (str(day),))}


def defer(db, day, key):
    if key not in TOPICS:
        raise ValueError("テーマを確認してください。")
    holds(db, day)
    db.execute("INSERT OR IGNORE INTO agent_holds VALUES(?,?)", (str(day), key))


def restore(db, day, key):
    holds(db, day)
    db.execute("DELETE FROM agent_holds WHERE day=? AND topic=?", (str(day), key))


def rest(db, day, enabled=None):
    if enabled is True:
        holds(db, day)
        db.execute("INSERT OR IGNORE INTO agent_holds VALUES(?, '*')", (str(day),))
    elif enabled is False:
        restore(db, day, "*")
    return "*" in holds(db, day)


def blanks(db, day, rows):
    from datetime import timedelta
    from .timed import exams, questions
    from .after_exam import anchors
    recent = [r for r in exams(db) if str(day-timedelta(days=6)) <= r["day"] <= str(day)]
    if not recent:
        return {}
    last = recent[-1]["id"]
    anchors(db)
    mark = db.execute("SELECT final_attempt FROM exam_coaching WHERE exam_id=?", (last,)).fetchone()
    if not mark:
        return {}
    submitted = {r["qid"] for r in rows if r["id"] > mark[0]}
    return {parse(r["qid"])[0]: r["qid"] for r in questions(db, last)
            if r["correct"] is None and r["qid"] not in submitted}


def followups(rows, confidence=None):
    """Only the most recent attempt per topic can request a transfer."""
    misses, hints = {}, {}
    for row in rows:
        qid = row["qid"]
        key = parse(qid)[0]
        hints.pop(key, None)
        if not independent(row):
            misses[qid] = row["day"]
        elif confidence and confidence.get(row["id"]) == "勘":
            hints[key] = "前回は勘で正解。別の条件で根拠を確認"
        elif qid in misses and misses[qid] < row["day"]:
            hints[key] = "別の日に解き直し成功。新しい条件で応用"
            del misses[qid]
        elif row["seconds"] > 60 * question(qid).mins:
            hints[key] = f"前回は自力で{row['seconds']}秒。別の条件で時間を短縮"
    return hints


COACHING = {
    "公式の選択": "使う公式の前提を先に書こう",
    "計算ミス": "最後に符号と分母を確かめよう",
    "条件の読み違い": "求める量と条件に印を付けよう",
    "時間不足": "途中式ごとに時間を区切ろう",
    "方針が立たない": "分かっている量を図にしよう",
    "その他": "前回と異なる手順を一つ試そう",
}


def plan(db, day, goal=Goal()):
    rows = attempts(history(db), day)
    limit = available(db, day, goal)
    weights = shares(db, day)
    from kit.training.confidence import ratings
    confidence = ratings(db)
    due = reviews(rows, day, confidence)
    from .notebook import notes
    causes = notes(db)
    missed = blanks(db, day, rows) if goal.kind == "auto" else {}
    seen = rows + [r for r in views(db) if r["day"] <= str(day)]
    practiced = {parse(r["qid"])[0] for r in rows if r["day"] == str(day)}
    known = {parse(r["qid"])[0] for r in seen}
    prompts = followups(rows, confidence)
    excluded = holds(db, day)
    if "*" in excluded:
        return []
    choices = []
    for key, topic in TOPICS.items():
        if key in excluded or topic.minutes > limit or topic.subject not in weights:
            continue
        if goal.subject and topic.subject != goal.subject:
            continue
        if key in missed:
            choices.append(((0,), Pick(missed[key], "直近の模試で未提出")))
            continue
        if due[key] and goal.kind != "new":
            order, pick = min(due[key])
            cause = causes.get(pick.qid, ("", ""))[0]
            if cause in COACHING:
                pick = Pick(pick.qid, f"{pick.reason}　{cause}対策　{COACHING[cause]}")
            choices.append((order, pick))
            continue
        if goal.kind == "review" or key in practiced:
            continue
        q = fresh(key, seen)
        if not q:
            continue
        weight = weights[topic.subject]
        reason = "新しい条件" if key in known else "未着手のテーマ"
        if key in prompts:
            reason = prompts[key]
        item = Pick(q.id, f"{reason}　数値演習の配分 {weight:.0%}")
        choices.append(((3 if key in prompts else 5, date.max, -weight, key in known, topic.minutes), item))
    selected = []
    for _, item in sorted(choices, key=lambda pair: pair[0]):
        if item.topic.minutes <= limit:
            selected.append(item)
            limit -= item.topic.minutes
    return selected


class Route(Single):
    """One scored action. The next one always gets a fresh decision."""

    def __init__(self, db, goal, item):
        super().__init__(db, question(item.qid), item.reason)
        self.goal = goal

    def finish(self, db, answer=None, *, rating=None, mode=None):
        if date.today() != self.day:
            raise ValueError("日付が変わりました。院試Agentから新しい計画を開いてください。")
        return super().finish(db, answer, mode="desktop/院試Agent")

    def next_goal(self):
        from dataclasses import replace
        from math import ceil
        left = self.goal.minutes - max(self.problem.mins, ceil(self.elapsed / 60))
        return replace(self.goal, minutes=left) if left > 0 else None
