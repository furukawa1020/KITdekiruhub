"""Practice intermediate quantities independently from the original score."""
from datetime import date

from kit.db import connect
from kit.grading import correct, normalize, number
from . import Step, worked


def steps(qid):
    item = worked(qid)
    return item.steps or (Step("方針を使って最後の値を再計算してください。", item.answer,
                               item.hint + "　" + item.equation),)


def check(step, raw):
    if number(normalize(raw)) is None:
        raise ValueError("整数・小数・分数のいずれかで入力してください。")
    return correct(raw, (str(step.answer),))


def tables(db):
    db.execute("""CREATE TABLE IF NOT EXISTS agent_steps(
        qid TEXT, position INTEGER, mistakes INTEGER, passed INTEGER, day TEXT,
        PRIMARY KEY(qid,position))""")


def progress(db, qid):
    tables(db)
    rows = db.execute("SELECT * FROM agent_steps WHERE qid=? ORDER BY position", (qid,)).fetchall()
    return sum(r["passed"] for r in rows), sum(r["mistakes"] for r in rows)


def submit_step(db, qid, index, raw):
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    if index != progress(db, qid)[0] or not 0 <= index < len(steps(qid)):
        raise ValueError("別の画面で進みました。院試Agentから開き直してください。")
    ok = check(steps(qid)[index], raw)
    db.execute("""INSERT INTO agent_steps VALUES(?,?,?,?,?)
                  ON CONFLICT(qid,position) DO UPDATE SET
                  mistakes=mistakes+excluded.mistakes, passed=excluded.passed, day=excluded.day""",
               (qid, index, int(not ok), int(ok), str(date.today())))
    return ok


def unfinished(db):
    tables(db)
    rows = db.execute("""SELECT qid, SUM(passed) FROM agent_steps
                         GROUP BY qid ORDER BY MAX(day) DESC, qid""")
    return [qid for qid, count in rows if count < len(steps(qid))]


def transfer(db, qid, day, minutes=10):
    from kit.history import history
    from . import TOPICS, parse
    from .pilot import Goal, available, holds, shares
    from .plan import fresh, Pick, attempts
    from .timed import views
    key = parse(qid)[0]
    topic = TOPICS[key]
    if (progress(db, qid)[0] != len(steps(qid)) or holds(db, day) & {"*", key}
            or topic.subject not in shares(db, day) or not minutes
            or topic.minutes > available(db, day, Goal(minutes))):
        return None
    seen = attempts(history(db), day) + list(views(db)) + [{"qid": qid}]
    other = fresh(key, seen)
    return Pick(other.id, "途中式の補習後に別の条件で自力確認") if other else None


def practice(app, qid, expected, minutes):
    from .pilot import Goal, Route
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        item = transfer(db, qid, date.today(), minutes)
        if item and item == expected:
            app.session = Route(db, Goal(item.topic.minutes), item)
        else:
            item = None
    if item:
        app.next_question()
    else:
        show(app, qid, minutes)


def show(app, qid, minutes=10):
    from kit.desktop import frame, button, entry, label, INK, GREEN, PURPLE, SUB
    from .dashboard import show as back
    tasks = steps(qid)
    with connect() as db:
        index, misses = progress(db, qid)
    box = app.screen("学習記録", "途中式を確かめる", "STEPS")
    app.busy = True
    label(box, "補習は元の成績や復習日を変えません。", 15, SUB)
    label(box, f"確認済み {index}段階　途中式の誤答 {misses}回", 15, SUB)
    label(box, worked(qid).prompt, 17, pady=10)
    if index == len(tasks):
        label(box, "手順を確認できました。", 19, bold=True)
        label(box, worked(qid).explanation, 16, SUB, pady=8)
        with connect() as db:
            other = transfer(db, qid, date.today(), minutes)
        if other:
            button(frame(box, pady=5), f"別の条件で自力確認　約{other.topic.minutes}分",
                   lambda: practice(app, qid, other, minutes), INK, GREEN)
        else:
            label(box, "時間や出題条件に合う別の問題はありません。", 15, SUB)
    else:
        step = tasks[index]
        label(box, f"手順 {index+1}/{len(tasks)}　{step.prompt}", 19, bold=True, pady=8)
        row = frame(box)
        field = entry(row)
        field.focus_set()
        note = label(box, "", 16, PURPLE, pady=10)
        actions = frame(box, pady=4)

        def grade():
            if field["state"] == "disabled":
                return
            try:
                with connect() as db:
                    ok = submit_step(db, qid, index, field.get())
            except ValueError as exc:
                note.configure(text=str(exc))
                return
            if ok:
                field.configure(state="disabled")
                submit.configure(state="disabled")
                note.configure(text=f"正解　{step.answer}　{step.method}")
                button(actions, "次の手順へ" if index+1 < len(tasks) else "補習を終える",
                       lambda: show(app, qid, minutes), INK, GREEN)
            else:
                note.configure(text="もう一度　" + step.method)
                field.selection_range(0, "end")
                field.focus_set()

        submit = button(row, "途中式を採点", grade, INK, GREEN)
        field.bind("<Return>", lambda e: grade())
    button(frame(box, pady=10), "院試Agentに戻る", lambda: back(app))
