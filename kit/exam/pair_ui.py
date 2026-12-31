"""Native two-step practice."""
from datetime import date
from time import monotonic
from kit.db import connect
from . import pairs


def start(app, key, seed, plan=None):
    from kit.desktop import label, button, entry, frame, INK, GREEN
    from . import tutor
    day = date.today()
    from .cross import defaults, weights, pilot
    with connect() as db:
        plan = plan or defaults(db)
        subject = pairs.TOPICS[key].subject
        if (pilot.rest(db, day) or not weights(db, day, plan).get(subject)
                or pilot.available(db, day, pilot.Goal(plan.minutes)) < pairs.Task.mins
                or pairs.TOPICS[key].group in pilot.holds(db, day)
                or plan.quiet and subject == "code"):
            raise ValueError("志望先・休止設定・空き時間を確認してください。")
        pairs.open_case(db, key, seed)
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
        from dataclasses import replace
        from math import ceil
        left = plan.minutes - max(pairs.Task.mins, ceil(elapsed/60))
        remaining = replace(plan, minutes=left, last_subject=subject) if left > 0 else None
        if all(scores):
            from .cross import related
            with connect() as db:
                item = related(db, day, remaining, key)
            if item:
                button(frame(feedback), f"通常問題で確認　{item.title}　{item.q.mins}分",
                       lambda: tutor.start(app, day, remaining, item, related_key=key))
        tutor.follow(app, feedback, remaining)

    row = frame(box, pady=12)
    button(row, "2問を採点する", submit, INK, GREEN)
    button(row, "提出せず戻る", lambda: tutor.show(app, plan))
