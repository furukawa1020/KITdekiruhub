"""Display actual local exams, independently of practice and external scores."""
from kit.db import connect


def english_history(db):
    db.execute("""CREATE TABLE IF NOT EXISTS english_exams(
        id INTEGER PRIMARY KEY, day TEXT, score INTEGER, submitted INTEGER, seconds INTEGER)""")
    return db.execute("SELECT * FROM english_exams ORDER BY day DESC, id DESC LIMIT 10").fetchall()


def show(app):
    from kit.desktop import frame, label, button, rule, INK, GREEN, SUB
    from .mini import MiniExam
    box = app.screen("学習記録", "模試の記録", "EXAMS")
    with connect() as db:
        papers = english_history(db)
    button(frame(box), "8分の英語模試", lambda: MiniExam(app), INK, GREEN)
    rule(box)
    label(box, "英語　直近10回", 18, bold=True)
    if not papers:
        label(box, "まだ記録がありません。", 15, SUB)
    for r in papers:
        label(box, f"{r['day']}　　{r['score']} / 8 点　　提出 {r['submitted']} 問　　"
                   f"{r['seconds']//60}分{r['seconds']%60:02}秒", 16, pady=4)
