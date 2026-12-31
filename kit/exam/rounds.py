"""Track integrated sessions without copying the student's answers."""
from dataclasses import asdict, replace
from datetime import date, timedelta
from math import ceil
import json

from kit.bank import lookup
from kit.history import history, insert_attempt, independent
from kit.training.session import Single
from .cross import Plan, Option, weights
from . import pilot


def setup(db):
    history(db)
    db.execute("CREATE TABLE IF NOT EXISTS cross_views(qid TEXT PRIMARY KEY, day TEXT)")
    db.execute("""CREATE TABLE IF NOT EXISTS cross_run(
        id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, qid TEXT NOT NULL,
        reason TEXT NOT NULL, settings TEXT NOT NULL, helped INTEGER DEFAULT 0,
        attempt INTEGER UNIQUE REFERENCES attempts(id) ON DELETE CASCADE)""")


class Run(Single):
    def __init__(self, db, plan, item, number=None):
        super().__init__(db, item.q, item.why)
        self.plan = plan
        setup(db)
        self.number = number or db.execute("""INSERT INTO cross_run(day,qid,reason,settings)
            VALUES(?,?,?,?)""", (str(self.day), item.q.id, item.why, json.dumps(asdict(plan)))).lastrowid
        db.execute("INSERT OR IGNORE INTO cross_views VALUES(?,?)", (self.problem.id, str(self.day)))
        if self.problem.id.startswith("v-x-"):
            from .timed import mark
            mark(db, [self.problem])

    def advance(self, db):
        q = super().advance(db)
        if q:
            row = db.execute("SELECT helped FROM cross_run WHERE id=? AND attempt IS NULL",
                             (self.number,)).fetchone()
            if not row:
                raise ValueError("この練習はすでに終了しています。")
            self.helped = bool(row[0])
        return q

    def mark_hint(self, db):
        db.execute("UPDATE cross_run SET helped=1 WHERE id=? AND attempt IS NULL", (self.number,))
        self.helped = True

    def save_attempt(self, db, q, ok, elapsed, mode):
        if self.day != date.today():
            raise ValueError("日付が変わりました。総合おまかせを開き直してください。")
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT helped FROM cross_run WHERE id=? AND attempt IS NULL",
                         (self.number,)).fetchone()
        if not row:
            raise ValueError("この練習はすでに終了しています。")
        self.helped = self.helped or bool(row[0])
        attempt = insert_attempt(db, q, ok, self.helped, elapsed, mode, self.day)
        db.execute("UPDATE cross_run SET attempt=? WHERE id=?", (attempt, self.number))
        return attempt

    def remaining_plan(self):
        left = self.plan.minutes - max(self.problem.mins, ceil(self.elapsed / 60))
        return replace(self.plan, minutes=left, last_subject=self.problem.subject) if left > 0 else None


def pending(db, day):
    setup(db)
    return db.execute("SELECT * FROM cross_run WHERE day=? AND attempt IS NULL ORDER BY id DESC",
                      (str(day),)).fetchall()


def resume(db, number):
    day = date.today()
    row = next((r for r in pending(db, day) if r["id"] == number), None)
    if not row:
        raise ValueError("当日の未提出の問題を選んでください。")
    data = json.loads(row["settings"])
    data["skip"] = tuple(data["skip"])
    plan = Plan(**data)
    q = lookup(row["qid"])
    if (pilot.rest(db, day) or q.mins > pilot.available(db, day, pilot.Goal(plan.minutes))
            or not weights(db, day, plan).get(q.subject)
            or q.id.startswith("v-x-") and q.id.split("-")[2] in pilot.holds(db, day)):
        raise ValueError("残り時間、休止設定、志望先を確認してください。")
    return Run(db, plan, Option(q, row["reason"], 0), number)


def cancel(db, number):
    setup(db)
    db.execute("DELETE FROM cross_run WHERE id=? AND attempt IS NULL", (number,))


def recent(db, day, days=1):
    setup(db)
    return db.execute("""SELECT a.* FROM attempts a JOIN cross_run c ON a.id=c.attempt
        WHERE a.day BETWEEN ? AND ? ORDER BY a.day,a.id""",
                      (str(day-timedelta(days=days-1)), str(day))).fetchall()


def counts(db, day):
    from collections import Counter
    from kit.training.confidence import ratings
    rows = recent(db, day)
    confidence = ratings(db)
    result = Counter()
    for r in rows:
        if r["subject"] == "oral":
            result["自己評価"] += 1
        elif not r["ok"]:
            result["失点"] += 1
        elif r["helped"]:
            result["支援あり"] += 1
        elif confidence.get(r["id"]) == "勘":
            result["勘で正解"] += 1
        else:
            result["自力正解"] += 1
    return result


def weak(db, day):
    from collections import defaultdict
    losses = defaultdict(set)
    for row in recent(db, day, 14):
        if independent(row):
            continue
        try:
            item = Option(lookup(row["qid"]), "", 0)
        except ValueError:
            continue  # a local, user-supplied question may have been removed
        losses[item.group, item.title].add(row["day"])
    return sorted(((k, title, len(days)) for (k, title), days in losses.items()),
                  key=lambda item: (-item[2], item[1]))
