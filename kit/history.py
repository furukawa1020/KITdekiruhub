from datetime import date


def history(db):
    db.execute("""CREATE TABLE IF NOT EXISTS attempts(
        id INTEGER PRIMARY KEY, day TEXT, qid TEXT, subject TEXT,
        ok INTEGER, helped INTEGER, seconds INTEGER, mode TEXT)""")
    return db.execute("SELECT * FROM attempts ORDER BY day,id").fetchall()


def record(db, q, ok, helped=False, seconds=0, mode="practice", day=None):
    history(db)
    with db:
        return insert_attempt(db, q, ok, helped, seconds, mode, day)


def insert_attempt(db, q, ok, helped, seconds, mode, day):
    """Append to an initialized attempts table inside the caller's transaction."""
    attempt = db.execute("""INSERT INTO attempts(day,qid,subject,ok,helped,seconds,mode)
        VALUES(?,?,?,?,?,?,?)""", (str(day or date.today()), q.id, q.subject, bool(ok),
                                   bool(helped), max(0, int(seconds)), mode)).lastrowid
    from kit.training.exposure import submitted
    submitted(db, q, attempt)
    return attempt


def independent(row):
    return bool(row["ok"] and not row["helped"])
