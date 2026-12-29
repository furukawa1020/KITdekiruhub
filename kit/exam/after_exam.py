"""One next exercise per submitted exam, superseded by later numeric practice."""
from datetime import date, timedelta

from kit.db import connect
from kit.history import history
from . import TOPICS, parse, question
from .plan import fresh


def anchors(db):
    db.execute("""CREATE TABLE IF NOT EXISTS exam_coaching(
        exam_id INTEGER PRIMARY KEY REFERENCES numeric_exams(id), final_attempt INTEGER)""")


def remember(db, exam_id):
    anchors(db)
    db.execute("""INSERT INTO exam_coaching(exam_id,final_attempt)
                  SELECT ?, COALESCE(MAX(id),0) FROM attempts""",(exam_id,))


def suggestion(db, day):
    from .timed import exams, questions, views
    records = exams(db)
    if not records:
        return None
    last = records[-1]
    if not day-timedelta(days=6) <= date.fromisoformat(last["day"]) <= day:
        return None
    anchors(db)
    anchor = db.execute("SELECT final_attempt FROM exam_coaching WHERE exam_id=?",
                        (last["id"],)).fetchone()
    if not anchor:
        return None
    attempts = history(db)
    if any(r["id"]>anchor[0] and r["qid"].startswith("v-x-") for r in attempts):
        return None
    items = questions(db,last["id"])
    for result,reason in ((None,"未提出だった問題です。時間を気にせず、まず式を立ててみましょう。"),
                          (0,"前回間違えた問題です。解説を開く前にもう一度解いてみましょう。")):
        for row in items:
            if row["correct"] == result:
                return question(row["qid"]),reason

    def over(row):
        return (row["seconds"] or 0)-question(row["qid"]).mins*60

    seen = attempts+views(db)
    for row in sorted(items,key=over,reverse=True):
        key = parse(row["qid"])[0]
        other = fresh(key,seen)
        if other:
            delta = over(row)
            if delta>0:
                return other,f"正解まで目安より{delta}秒長くかかった分野です。別の数値で手順を確かめましょう。"
            return other,"全問正解です。別の条件でも同じ考え方が使えるか試しましょう。"
    if items:
        return question(items[0]["qid"]),"全問正解です。未出の候補がないので、手順をもう一度確かめましょう。"
    return None


def offer(app,box):
    from kit.desktop import label, button, frame, SUB, PURPLE
    with connect() as db:
        choice = suggestion(db,date.today())
    if choice:
        q,reason = choice
        title = TOPICS[parse(q.id)[0]].title
        label(box,f"模試の次の1問　{title}（約{q.mins}分）",17,PURPLE,True,pady=(12,3))
        label(box,reason,15,SUB)
        button(frame(box,pady=5),"模試の次の1問を解く",lambda:app.single(q,reason))
