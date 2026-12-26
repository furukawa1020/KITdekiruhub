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
        code = code_history(db)
    row = frame(box)
    button(row, "8分の英語模試", lambda: MiniExam(app), INK, GREEN)
    button(row, "15分の実装模試", app.code_exam)
    rule(box)
    label(box, "実装　直近10回", 18, bold=True)
    if not code:
        label(box, "まだ記録がありません。", 15, SUB)
    for day, key, elapsed, status in code:
        label(box, f"{day}　　{key.upper()}　　{status}　　{elapsed//60}分{elapsed%60:02}秒", 16, pady=4)
    rule(box)
    label(box, "英語　直近10回", 18, bold=True)
    if not papers:
        label(box, "まだ記録がありません。", 15, SUB)
    for r in papers:
        label(box, f"{r['day']}　　{r['score']} / 8 点　　提出 {r['submitted']} 問　　"
                   f"{r['seconds']//60}分{r['seconds']%60:02}秒", 16, pady=4)


def code_history(db):
    from kit.history import history
    history(db)
    rows = db.execute("""SELECT day,qid,ok,seconds FROM attempts WHERE mode='exam/code'
                         ORDER BY day DESC, id DESC LIMIT 10""")
    return [(r["day"], r["qid"], r["seconds"],
             "通過" if r["ok"] else "時間超過" if r["seconds"] > 900 else "未通過")
            for r in rows]
