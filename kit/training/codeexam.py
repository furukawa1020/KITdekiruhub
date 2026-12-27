from kit.agent import Request, Session
from kit.bank import bank
from kit.commands.codebook import CASES
from kit.history import history


class CodeExam(Session):
    exam = True

    def __init__(self, db, limit=15):
        super().__init__(db, Request(limit=limit, focus="code", one=True))
        rows = history(db)
        seen = {row["qid"]: row["id"] for row in rows}
        from .exposure import displays
        viewed = displays(db)
        options = [q for q in bank().values() if q.id in CASES and q.mins <= limit]
        self.tasks = sorted(options, key=lambda q: (q.id in seen or q.id in viewed, seen.get(q.id, 0), -q.level, -q.mins))
        self.seen = set(seen) | set(viewed)

    def choices(self, db):
        if self.total or self.tried:
            return []
        return [(q, "1回提出・ヒントなし・" + ("再挑戦" if q.id in self.seen else "初見"))
                for q in self.tasks]
