from kit.agent import Request, Session
from kit.history import history
from .select import daily, diagnosis
from .preferences import settings


class Guided(Session):
    def __init__(self, db, kind="daily", limit=None):
        config = settings(db)
        if limit is None:
            limit = config.minutes if kind == "daily" else 12
        self.share = config.percent / 100
        super().__init__(db, Request(limit=limit))
        self.kind = kind
        self.initial = diagnosis(history(db), limit) if kind == "diagnosis" else []

    def choices(self, db):
        if self.kind == "diagnosis":
            return [(q, "初回チェック") for q in self.initial
                    if q.id not in self.tried and q.mins <= self.remaining]
        return daily(db, self.day, self.remaining, self.tried, self.share)


class Single(Session):
    """A separate attempt never replaces the original result."""
    def __init__(self, db, q, why=None):
        super().__init__(db, Request(limit=q.mins, one=True))
        self.problem = q
        self.why = why or "1問集中"

    def choices(self, db):
        if self.tried:
            return []
        return [(self.problem, self.why)]
