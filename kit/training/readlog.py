"""The two judgments belong to one answer and are always stored together."""
from datetime import date
from .reading import ITEMS


def rows(db):
    db.execute("""CREATE TABLE IF NOT EXISTS reading_log(
        id INTEGER PRIMARY KEY, day TEXT, qid TEXT, correct INTEGER, supported INTEGER)""")
    return db.execute("SELECT * FROM reading_log ORDER BY day,id").fetchall()


def save(db, key, result, day=None):
    rows(db)
    db.execute("INSERT INTO reading_log(day,qid,correct,supported) VALUES(?,?,?,?)",
               (str(day or date.today()), key, *result))


def ordered(db, day=None):
    today = str(day or date.today())
    latest = {r["qid"]: r for r in rows(db) if r["day"] <= today}

    def rank(key):
        r = latest.get(key)
        if r is None:
            return 1, "", 0
        if r["day"] == today:
            return 3, today, r["id"]
        return (2 if r["correct"] and r["supported"] else 0), r["day"], r["id"]

    return sorted(ITEMS, key=rank)


def breakdown(db):
    from collections import Counter
    latest = {r["qid"]: (bool(r["correct"]), bool(r["supported"]))
              for r in rows(db) if r["qid"] in ITEMS}
    retry = [key for key in ordered(db) if key in latest and not all(latest[key])]
    return Counter(latest.values()), retry


def trio(db, day=None):
    """Each passage appears at most once, even when both questions are due."""
    topics = {}
    for key in ordered(db, day):
        topics.setdefault(ITEMS[key].topic, key)
        if len(topics) == 3:
            break
    return tuple(topics.values())
