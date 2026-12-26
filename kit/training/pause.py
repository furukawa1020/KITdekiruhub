"""Save a daily drill between questions. Never serialize source code or answers."""
from datetime import date
import json

from kit.db import connect
from .session import Guided


def checkpoint(db, day):
    db.execute("""CREATE TABLE IF NOT EXISTS checkpoint(
        id INTEGER PRIMARY KEY CHECK(id=1), day TEXT, minutes INTEGER, share REAL,
        tried TEXT, finished TEXT, passed INTEGER)""")
    return db.execute("SELECT * FROM checkpoint WHERE day=? AND id=1", (str(day),)).fetchone()


def pause(db, session):
    if (not isinstance(session, Guided) or session.kind != "daily"
            or session.current is not None or not session.finished or not session.remaining):
        raise ValueError("集中練習の採点後に中断してください。")
    checkpoint(db, session.day)
    db.execute("INSERT OR REPLACE INTO checkpoint VALUES(1,?,?,?,?,?,?)",
               (str(session.day), session.remaining, session.share,
                json.dumps(sorted(session.tried)), json.dumps(sorted(session.finished)), session.passed))


def resume(db, day):
    saved = checkpoint(db, day)
    if saved is None:
        raise ValueError("再開できる練習がありません。")
    s = Guided(db, limit=saved["minutes"])
    s.day = day
    s.share = saved["share"]
    s.tried = set(json.loads(saved["tried"]))
    s.finished = set(json.loads(saved["finished"]))
    s.total = len(s.finished)
    s.passed = saved["passed"]
    db.execute("DELETE FROM checkpoint WHERE id=1")
    return s


def save_and_leave(app):
    from tkinter import messagebox
    with connect() as db:
        if checkpoint(db, date.today()) and not messagebox.askyesno(
                "集中練習", "前に中断した練習を今回の記録で置き換えますか？", parent=app.root):
            return
        pause(db, app.session)
    app.home()


def continue_drill(app):
    with connect() as db:
        app.session = resume(db, date.today())
    app.next_question()
