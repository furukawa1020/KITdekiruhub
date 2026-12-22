from kit.agent import Request, Session
from kit.history import history
from .select import daily, diagnosis


class Guided(Session):
    def __init__(self, db, kind="daily", limit=15):
        super().__init__(db, Request(limit=limit))
        self.kind = kind
        self.initial = diagnosis(history(db), limit) if kind == "diagnosis" else []

    def choices(self, db):
        if self.kind == "diagnosis":
            return [(q, "初回チェック") for q in self.initial
                    if q.id not in self.tried and q.mins <= self.remaining]
        return daily(db, self.day, self.remaining, self.tried)


class Single(Session):
    """A separate attempt never replaces the original result."""
    def __init__(self, db, q):
        super().__init__(db, Request(limit=q.mins, one=True))
        self.problem = q

    def choices(self, db):
        if self.tried:
            return []
        return [(self.problem, "1問集中")]
