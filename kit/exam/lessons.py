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


def show(app, qid, index=0):
    from kit.desktop import frame, button, entry, label, INK, GREEN, PURPLE, SUB
    from .dashboard import show as back
    tasks = steps(qid)
    box = app.screen("学習記録", "途中式を確かめる", "STEPS")
    app.busy = True
    label(box, "補習は元の成績や復習日を変えません。", 15, SUB)
    label(box, worked(qid).prompt, 17, pady=10)
    if index == len(tasks):
        label(box, "手順を確認できました。", 19, bold=True)
        label(box, worked(qid).explanation, 16, SUB, pady=8)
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
                ok = check(step, field.get())
            except ValueError as exc:
                note.configure(text=str(exc))
                return
            if ok:
                field.configure(state="disabled")
                submit.configure(state="disabled")
                note.configure(text=f"正解　{step.answer}　{step.method}")
                button(actions, "次の手順へ" if index+1 < len(tasks) else "補習を終える",
                       lambda: show(app, qid, index+1), INK, GREEN)
            else:
                note.configure(text="もう一度　" + step.method)
                field.selection_range(0, "end")
                field.focus_set()

        submit = button(row, "途中式を採点", grade, INK, GREEN)
        field.bind("<Return>", lambda e: grade())
    button(frame(box, pady=10), "院試Agentに戻る", lambda: back(app))
