"""Select one actionable drill without opening it or consuming a first look."""
from dataclasses import dataclass, replace
from datetime import date, timedelta

from kit.bank import bank
from kit.commands.review import schedule
from kit.db import connect
from kit.history import history
from . import blind, lab, readlog
from .bugs import TASKS
from .metrics import measured
from .preferences import settings
from .priority import review_queue
from .reading import ITEMS
from .select import objective
from .skills import name, skill

TITLES = {"code": "実装", "english": "英語"}


def goals(db):
    db.execute("""CREATE TABLE IF NOT EXISTS weekly_goals(
        subject TEXT PRIMARY KEY, days INTEGER NOT NULL CHECK(days BETWEEN 0 AND 7))""")
    return {"code": 3, "english": 3, **dict(db.execute("SELECT * FROM weekly_goals"))}


def set_goals(db, code, english):
    values = {"code": code, "english": english}
    if any(type(n) is not int or not 0 <= n <= 7 for n in values.values()):
        raise ValueError("目標はそれぞれ0〜7日の整数で入力してください。")
    goals(db)
    db.executemany("INSERT OR REPLACE INTO weekly_goals VALUES(?,?)", values.items())


def activities(db, rows=None):
    """Include standalone drills once per day, without making them exam passes."""
    days = {s: set() for s in TITLES}
    for r in history(db) if rows is None else rows:
        if measured(r):
            days[r["subject"]].add(r["day"])
    lab.stats(db)
    days["code"].update(r[0] for r in db.execute("SELECT DISTINCT day FROM bug_log"))
    days["english"].update(r["day"] for r in readlog.rows(db))
    from .academic import records
    days["english"].update(r["day"] for r in records(db))
    return days


def week(db, day):
    start = str(day - timedelta(days=6))
    return {s: sorted(d for d in stamps if start <= d <= str(day))
            for s, stamps in activities(db).items()}


@dataclass(frozen=True)
class Action:
    subject: str
    kind: str
    key: str
    minutes: int
    title: str
    reason: str


def short_reviews(db, day):
    """Choose only the last result per drill, excluding today's attempts."""
    lab.stats(db)
    bugs = {r["topic"]: r["solved"] for r in db.execute(
        "SELECT * FROM bug_log WHERE day<? ORDER BY day,id", (str(day),))}
    reading = {r["qid"]: r["correct"] and r["supported"] for r in readlog.rows(db)
               if r["day"] < str(day)}
    return {"code": any(not v for k, v in bugs.items() if k in TASKS),
            "english": any(not v for k, v in reading.items() if k in ITEMS)}


def short_action(db, subject, day, group=None):
    if subject == "english":
        key = readlog.ordered(db, day)[0]
        return Action(subject, "reading", key, 3, ITEMS[key].title,
                      "根拠付き読解で、答えと根拠の文を一つずつ選びます。")
    lab.stats(db)
    latest = {r["topic"]: r["solved"] for r in db.execute(
        "SELECT * FROM bug_log WHERE day<=? ORDER BY day,id", (str(day),))}
    options = [k for k,t in TASKS.items() if t.skill == group]
    key = min(options or TASKS, key=lambda k: latest.get(k, .5))
    return Action(subject, "bug", key, 5, TASKS[key].title,
                  "反例を作って正しい出力を予想します。長い実装は次回に回せます。")


def choose(db, day, quick=False):
    plan = settings(db)
    weights = {"code": plan.percent, "english": 100-plan.percent}
    rows = [r for r in history(db) if r["day"] <= str(day)]
    days = week(db, day)
    targets = goals(db)
    items = bank()
    priority = review_queue(db, rows, day, items)
    due = schedule([r for r in rows if measured(r)])
    retries = short_reviews(db, day)
    ranked = []
    for subject, share in weights.items():
        if not share or str(day) in days[subject]:
            continue
        queue = [items[k] for k in priority if items[k].subject == subject]
        regular = [items[k] for k in sorted(due, key=due.get) if due[k] <= day
                   and k in items and items[k].subject == subject and objective(items[k])]
        review = queue or regular
        limit = 5 if quick else plan.minutes
        q = next((q for q in queue + regular if q.mins <= limit), None)
        if quick or limit <= 5 or (review and not q) or (retries[subject] and not queue):
            group = skill(review[0].id, subject) if review else None
            action = short_action(db, subject, day, group)
        elif q:
            action = Action(subject, "review", q.id, q.mins, name(skill(q.id, subject)),
                            priority.get(q.id, "定期復習の期日です。"))
        else:
            q = blind.pick(db, subject, limit, day)
            if q:
                action = Action(subject, "blind", q.id, q.mins, "初見チャレンジ",
                                "未表示の問題を、時間内にヒントなしで解きます。")
            else:
                action = short_action(db, subject, day)
        # A missed review takes precedence over the remaining weekly target.
        gap = max(0, targets[subject] - len(days[subject]))
        if retries[subject] and not queue and action.kind in ("reading", "bug"):
            action = replace(action, reason="前回の短い練習を再確認します。" + action.reason)
        ranked.append(((not queue, not retries[subject], not regular, -gap, -share), action))
    return min(ranked, key=lambda pair: pair[0])[1] if ranked else None


def launch(app, action):
    from .reader import Reader
    if action.kind == "reading":
        return Reader(app, action.key)
    if action.kind == "bug":
        return lab.Exercise(app, action.key)
    q = bank()[action.key]
    if action.kind == "review":
        return app.single(q, action.reason)
    with connect() as db:
        app.session = blind.Trial(db, q, "初見チャレンジ")
    app.next_question()


def show(app, quick=False, saved=False):
    from kit.desktop import frame, label, button, entry, rule, INK, GREEN, PURPLE, SUB
    day = date.today()
    with connect() as db:
        action = choose(db, day, quick)
        days, targets = week(db, day), goals(db)
    box = app.screen("今日の提案", "今日のコーチ", "COACH    /    実装と英語")
    if action:
        label(box, f"{TITLES[action.subject]}　{action.title}　約{action.minutes}分", 21, PURPLE, True, pady=8)
        label(box, action.reason, 17)
        row = frame(box, pady=14)
        button(row, "この1問を始める", lambda: launch(app, action), INK, GREEN)
        button(row, "通常に戻す" if quick else "5分でできる練習", lambda: show(app, not quick))
    else:
        label(box, "今日の対象科目は練習済みです。お疲れさまでした。", 18, PURPLE, True, pady=10)
    rule(box)
    label(box, "直近7日の練習日と週間目標", 19, bold=True)
    label(box, "反例・根拠付き読解を含め、科目ごとに1日1回数えます。", 15, SUB, pady=6)
    fields = {}
    for subject, title in TITLES.items():
        stamps = days[subject]
        detail = "　".join(d[5:].replace("-", "/") for d in stamps) or "まだありません"
        label(box, f"{title}　{len(stamps)}日　　{detail}", 16, bold=True, pady=(10, 3))
        row = frame(box)
        fields[subject] = entry(row, str(targets[subject]), width=4)
        label(row, " 日を目標にする（0で目標なし）", 15, SUB, padx=8)
    note = label(box, "週間目標を保存しました" if saved else "", 15, PURPLE, pady=5)

    def save():
        try:
            values = [int(fields[s].get()) for s in TITLES]
            with connect() as db:
                set_goals(db, *values)
        except ValueError:
            note.configure(text="目標はそれぞれ0〜7日の整数で入力してください。")
            return
        show(app, quick, saved=True)

    row = frame(box, pady=8)
    button(row, "目標を保存", save)
    from . import proof, reader
    button(row, "初回の通過と失点", lambda: proof.show(app))
    button(row, "読解3問", lambda: reader.start_set(app))
    button(frame(box, pady=8), "今日の提案へ", app.home)
