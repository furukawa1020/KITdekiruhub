"""Native two-step practice."""
from datetime import date
from time import monotonic
from kit.db import connect
from . import pairs


def start(app, key, seed):
    from kit.desktop import label, button, entry, frame, INK, GREEN
    from . import tutor
    day = date.today()
    task = pairs.exercise(key, seed)
    box = app.screen("", pairs.TOPICS[key].title, "二段階演習　約3分")
    app.busy = True
    label(box, task.context, 19, bold=True)
    label(box, "数値のみ。割り切れない場合は分数で答えます。", 15)
    fields = []
    for i, part in enumerate((task.first, task.second), 1):
        label(box, f"{i}　{part.prompt}", 17, pady=8)
        fields.append(entry(frame(box)))
    fields[0].focus_set()
    started = monotonic()

    def submit():
        scores = task.grade(*(field.get() for field in fields))
        if day != date.today():
            raise ValueError("日付が変わりました。練習を開き直してください。")
        elapsed = monotonic() - started
        with connect() as db:
            pairs.save(db, day, key, seed, scores, elapsed)
        feedback = app.screen("", f"{sum(scores)}/2 正解", "二段階演習")
        label(feedback, task.context, 16)
        for ok, part in zip(scores, (task.first, task.second)):
            label(feedback, ("正解　" if ok else "見直し　")+part.prompt, 17, bold=True, pady=8)
            label(feedback, f"答え　{part.answer}　{part.method}")
        button(frame(feedback), "総合おまかせへ", lambda: tutor.show(app))

    row = frame(box, pady=12)
    button(row, "2問を採点する", submit, INK, GREEN)
    button(row, "提出せず戻る", lambda: tutor.show(app))
