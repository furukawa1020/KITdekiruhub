"""Keep first display distinct from first submission, including abandoned tasks."""
from kit.history import history


def displays(db):
    db.execute("""CREATE TABLE IF NOT EXISTS displays(
        qid TEXT PRIMARY KEY, opened TEXT NOT NULL, views INTEGER NOT NULL,
        previously_answered INTEGER NOT NULL, first_attempt INTEGER)""")
    return {r["qid"]: r for r in db.execute("SELECT * FROM displays")}


def opened(db, q, day):
    if q.subject not in ("code", "english"):
        return
    displays(db)
    answered = any(r["qid"] == q.id for r in history(db))
    db.execute("""INSERT INTO displays VALUES(?,?,1,?,NULL)
        ON CONFLICT(qid) DO UPDATE SET views=views+1""", (q.id, str(day), answered))


def submitted(db, q, attempt):
    if q.subject in ("code", "english") and db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='displays'").fetchone():
        db.execute("""UPDATE displays SET first_attempt=? WHERE qid=? AND views=1
                   AND previously_answered=0 AND first_attempt IS NULL""", (attempt, q.id))
