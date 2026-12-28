"""Desktop entry points for numerical exercises."""
from kit.commands.subjects import SUBJECTS
from kit.db import connect
from kit.history import history
from . import TOPICS, parse, question, worked


def fresh(key, rows):
    """Different seeds may yield identical text. Exclude the entire seen prompt."""
    prefix = f"v-x-{key}-"
    used = {r["qid"] for r in rows if r["qid"].startswith(prefix)}
    prompts = {worked(qid).prompt for qid in used}
    # Bound the search even for finite families such as recursive call counts.
    start = len(used)
    for seed in range(start, start+128):
        qid = prefix + str(seed)
        if qid not in used and worked(qid).prompt not in prompts:
            return question(qid)
    return None


def show(app):
    from kit.desktop import frame, button, label, entry, rule, SUB, PURPLE
    box = app.screen("科目を選ぶ", "院試の数値演習", "EXERCISES")
    label(box, "答えは整数・小数・分数で入力します。例　−2　0.25　1/4", 15, SUB)
    label(box, "同じ問題を開くには、解説に出た問題番号を入力してください。", 15, SUB, pady=(10, 5))
    row = frame(box)
    field = entry(row, width=22, padx=(0, 8))
    error = label(box, "", 14, PURPLE)

    def by_id():
        try:
            q = question(field.get().strip().lower())
        except ValueError as exc:
            error.configure(text=str(exc))
            return
        app.single(q, "番号を指定して練習")

    button(row, "番号で開く", by_id)
    field.bind("<Return>", lambda event: by_id())
    rule(box)
    label(box, "科目から選ぶ", 19, bold=True)
    for i, subject in enumerate(dict.fromkeys(t.subject for t in TOPICS.values())):
        if i % 2 == 0:
            row = frame(box, pady=4)
        b = button(row, SUBJECTS[subject], lambda s=subject: topics(app, s), fill="x", expand=True)
        b.configure(width=16)


def topics(app, subject):
    from kit.desktop import frame, button, label, SUB, INK, GREEN
    box = app.screen("科目を選ぶ", SUBJECTS[subject], "EXERCISES")
    label(box, "数値や条件を変えて練習できます。採点後に解法を確認しましょう。", 15, SUB)
    with connect() as db:
        rows = history(db)
    for key, item in TOPICS.items():
        if item.subject != subject:
            continue
        q = fresh(key, rows)
        title = f"{item.title}　約{item.minutes}分"
        if q is None:
            title += "　既習問題"
            known = next(r["qid"] for r in reversed(rows) if r["qid"].startswith(f"v-x-{key}-"))
            q = question(known)
        button(frame(box, pady=7), title, lambda value=q: app.single(value, "テーマ別練習"), INK, GREEN)
    button(frame(box, pady=10), "院試の数値演習へ", lambda: show(app))


def feedback(app, box, q, answer):
    from kit.desktop import frame, button, label, PURPLE, SUB
    key, _ = parse(q.id)
    note = worked(q.id).feedback(answer)
    if note:
        label(box, note, 17, PURPLE, True, pady=5)
    label(box, f"{TOPICS[key].title}　問題番号 {q.id}", 15, SUB)
    with connect() as db:
        other = fresh(key, history(db))
    row = frame(box, pady=8)
    if other:
        button(row, "数値を変えて解く", lambda: app.single(other, "同じテーマの類題"))
    else:
        label(box, "新しい条件の候補が尽きました。別のテーマも選べます。", 15, SUB)
    button(row, "同じ問題に再挑戦", lambda: app.single(q, "解き直し"))
    button(frame(box), "院試の数値演習へ", lambda: show(app))
