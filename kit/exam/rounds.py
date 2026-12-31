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
        if self.problem.id.startswith("v-x-"):
            from .timed import mark
            mark(db, [self.problem])

    def save_attempt(self, db, q, ok, elapsed, mode):
        attempt = insert_attempt(db, q, ok, self.helped, elapsed, mode, self.day)
        db.execute("UPDATE cross_run SET attempt=? WHERE id=?", (attempt, self.number))
        return attempt

    def remaining_plan(self):
        left = self.plan.minutes - max(self.problem.mins, ceil(self.elapsed / 60))
        return replace(self.plan, minutes=left) if left > 0 else None
