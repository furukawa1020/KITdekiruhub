"""Same-day practice sets. The attempt log is the source of completion state."""
from datetime import date

from kit.agent import Request, Session
from kit.history import history
from . import question
from .plan import Pick


def tables(db):
    db.execute("""CREATE TABLE IF NOT EXISTS exam_sets(
        id INTEGER PRIMARY KEY, day TEXT NOT NULL, minutes INTEGER NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS exam_items(
        run INTEGER REFERENCES exam_sets(id), position INTEGER, qid TEXT NOT NULL,
        reason TEXT NOT NULL, helped INTEGER DEFAULT 0,
        PRIMARY KEY(run, position), UNIQUE(run, qid))""")


def mode(run):
    return f"desktop/院試/{run}"


def pending(db, day):
    tables(db)
    completed = {(r["mode"], r["qid"]) for r in history(db) if r["day"] == str(day)}
    result = {}
    for run, minutes in db.execute("SELECT id,minutes FROM exam_sets WHERE day=? ORDER BY id DESC", (str(day),)):
        keys = [r[0] for r in db.execute("SELECT qid FROM exam_items WHERE run=?", (run,))]
        count = sum((mode(run), key) not in completed for key in keys)
        if count:
            result[run] = (minutes, count)
    return result


def create(db, day, minutes, picks):
    if not picks or sum(p.topic.minutes for p in picks) > minutes:
        raise ValueError("時間枠と問題を確認してください。")
    tables(db)
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    # Reopening the same plan must not reset an in-progress hint or create
    # another identical resume button.
    for run, (duration, count) in pending(db, day).items():
        if duration == minutes and count == len(picks):
            ids = [r[0] for r in db.execute(
                "SELECT qid FROM exam_items WHERE run=? ORDER BY position", (run,))]
            if ids == [p.qid for p in picks]:
                return run
    run = db.execute("INSERT INTO exam_sets(day,minutes) VALUES(?,?)", (str(day), minutes)).lastrowid
    db.executemany("INSERT INTO exam_items(run,position,qid,reason) VALUES(?,?,?,?)",
                   [(run, i, p.qid, p.reason) for i, p in enumerate(picks)])
    return run


class Practice(Session):
    def __init__(self, db, run, day=None):
        day = day or date.today()
        active = pending(db, day)
        if run not in active:
            raise ValueError("当日中の未完了セットを選んでください。")
        super().__init__(db, Request(limit=active[run][0]), day)
        self.run = run
        self.mode = mode(run)
        self.items = [Pick(r["qid"], r["reason"]) for r in db.execute(
            "SELECT * FROM exam_items WHERE run=? ORDER BY position", (run,))]
        self.assisted = {r[0] for r in db.execute(
            "SELECT qid FROM exam_items WHERE run=? AND helped=1", (run,))}
        self.refresh(db)

    def refresh(self, db):
        from kit.history import independent
        attempts = [r for r in history(db) if r["mode"] == self.mode]
        self.finished = {r["id"] for r in attempts}
        self.tried = {r["qid"] for r in attempts}
        self.total = len(attempts)
        self.passed = sum(map(independent, attempts))

    def choices(self, db):
        self.refresh(db)
        return [(question(p.qid), f"{self.total+1}/{len(self.items)}問　{p.topic.title}")
                for p in self.items if p.qid not in self.tried]

    def advance(self, db):
        q = super().advance(db)
        if q and q.id in self.assisted:
            self.helped = True
        return q

    def mark_hint(self, db):
        db.execute("UPDATE exam_items SET helped=1 WHERE run=? AND qid=?",
                   (self.run, self.current.id))
        self.assisted.add(self.current.id)

    def finish(self, db, answer=None, *, rating=None, mode=None):
        if not self.current:
            raise ValueError("採点する問題がありません。")
        # Serialize the duplicate check and insert if the same set is open twice.
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        self.refresh(db)
        if self.current.id in self.tried:
            raise ValueError("この問題は提出済みです。院試の数値演習から再開してください。")
        if db.execute("SELECT helped FROM exam_items WHERE run=? AND qid=?",
                      (self.run, self.current.id)).fetchone()[0]:
            self.helped = True
        return super().finish(db, answer, mode=self.mode)
