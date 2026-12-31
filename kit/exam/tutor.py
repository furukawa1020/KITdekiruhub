"""Native entry point to the integrated study planner."""
from dataclasses import replace
from datetime import date

from kit.commands.subjects import SUBJECTS
from kit.db import connect
from .cross import Plan, candidates


def save(app, plan):
    from .cross import defaults
    with connect() as db:
        clean = defaults(db, plan)
    show(app, clean)


def show(app, plan=None):
    from kit.desktop import button, frame, label, GREEN, INK, SUB
    day = date.today()
    with connect() as db:
        from .cross import defaults
        plan = plan or defaults(db)
        options = candidates(db, day, plan)
    box = app.screen("今日の提案", "総合おまかせ", "院試Agent")
    from .pilot import Goal, available
    with connect() as db:
        limit = available(db, day, Goal(plan.minutes))
    label(box, f"今回の上限 {limit}分　日予算の残りと指定時間の短い方を使います。", 15, SUB)
    from .rounds import pending
    with connect() as db:
        unfinished = pending(db, day)
    for r in unfinished:
        row = frame(box, pady=4)
        from kit.bank import lookup
        from .cross import Option
        try:
            task = Option(lookup(r["qid"]), r["reason"], 0)
        except ValueError:
            label(row, "元の問題が見つかりません。")
        else:
            button(row, f"再開　{task.title}（{r['qid']}）", lambda n=r["id"]: resume(app, n))
        button(row, "この中断を破棄", lambda n=r["id"]: cancel(app, plan, n))
    from kit.desktop import entry
    from .cross import duration
    row = frame(box, pady=6)
    value = entry(row, str(plan.minutes), width=5)
    button(row, "分に変更", lambda: show(app, replace(plan, minutes=duration(value.get()))))
    from .cross import schools
    from tkinter import ttk
    with connect() as db:
        names = [""] + schools(db, day)
    if plan.school and plan.school not in names:
        names.append(plan.school)
    menu = ttk.Combobox(frame(box), state="readonly", values=["全志望先", *names[1:]], width=35)
    menu.current(names.index(plan.school))
    menu.pack(side="left")
    menu.bind("<<ComboboxSelected>>", lambda e: show(app, replace(plan, school=names[menu.current()])))
    toggles = frame(box, pady=6)
    button(toggles, "通常に戻す" if plan.quiet else "静かな場所で",
           lambda: show(app, replace(plan, quiet=not plan.quiet)))
    button(toggles, "難度を戻す" if plan.light else "軽めにする",
           lambda: show(app, replace(plan, light=not plan.light)))
    button(toggles, "連続を許可" if plan.alternate else "科目を交互に",
           lambda: show(app, replace(plan, alternate=not plan.alternate)))
    modes = frame(box, pady=5)
    for key, text in (("auto", "自動"), ("review", "復習のみ"), ("new", "初見のみ")):
        button(modes, text, lambda k=key: show(app, replace(plan, mode=k)),
               GREEN if key == plan.mode else INK, INK if key == plan.mode else "white")
    row = frame(box, pady=6)
    button(row, "この設定を保存", lambda: save(app, plan))
    button(row, "初期設定に戻す", lambda: save(app, Plan()))
    if plan.focus:
        from . import TOPICS
        from kit.training.skills import name
        subject = TOPICS[plan.focus].title if plan.focus in TOPICS else name(plan.focus)
        button(frame(box), subject+" の限定を解除", lambda: show(app, replace(plan, focus="")))
    if plan.skip:
        button(frame(box), "見送った問題を戻す", lambda: show(app, replace(plan, skip=())))
    if options:
        from .cross import shortlist
        for index, item in enumerate(shortlist(options)):
            offer(app, box, day, plan, item, index)
    else:
        label(box, "現在の時間・志望先・休止設定で出せる問題はありません。", 16, SUB)
    from . import pair_ui
    button(frame(box), "二段階演習のテーマを選ぶ", lambda: pair_ui.browse(app, plan))
    button(frame(box, pady=8), "総合練習を振り返る", lambda: summary(app))
    button(frame(box, pady=10), "ホームに戻る", app.home)


def offer(app, box, day, plan, item, index=0):
    from kit.desktop import button, frame, label, INK, GREEN, SUB
    q = item.q
    label(box, f"{SUBJECTS[q.subject]}　{item.title}　約{q.mins}分", 19, bold=True, pady=6)
    label(box, item.why, 15, SUB)
    row = frame(box, pady=6)
    button(row, f"別案 {index} を開始" if index else "この課題を開始", lambda: start(app, day, plan, item), INK, GREEN)
    button(row, "今回は見送る", lambda: show(app, replace(plan, skip=plan.skip+(q.id,))))


def start(app, day, plan, item, *, related_key=None):
    from .cross import shortlist
    with connect() as db:
        from .cross import related
        if related_key:
            current = day == date.today() and item == related(db, day, plan, related_key)
        else:
            current = day == date.today() and item in shortlist(candidates(db, day, plan))
    if not current:
        return show(app, plan)
    from . import pair_ui, pairs
    if isinstance(item.q, pairs.Task):
        return pair_ui.start(app, item.q.key, item.q.seed, plan)
    from .rounds import Run
    with connect() as db:
        app.session = Run(db, plan, item)
    app.drafts.pop(item.q.id, None)
    app.next_question()


def follow(app, box, plan):
    from kit.desktop import label, frame, button, INK, GREEN
    day = date.today()
    with connect() as db:
        next_items = candidates(db, day, plan) if plan else []
    if next_items:
        from .pilot import Goal, available
        with connect() as db:
            left = available(db, day, Goal(plan.minutes))
        label(box, f"残りの枠は最大{left}分。次の提案です。", 16)
        offer(app, box, day, plan, next_items[0])
        button(frame(box), "別の候補を見る", lambda: show(app, plan))
    else:
        label(box, "この条件での練習はここまでです。")
    row = frame(box, pady=8)
    button(row, "総合の振り返り", lambda: summary(app))
    button(row, "ホームへ", app.home, INK, GREEN)


def resume(app, number):
    from .rounds import resume as restore
    with connect() as db:
        app.session = restore(db, number)
    app.next_question()


def cancel(app, plan, number):
    from .rounds import cancel as discard
    with connect() as db:
        discard(db, number)
    show(app, plan)


def summary(app):
    from kit.desktop import label, frame, button
    from .rounds import counts
    box = app.screen("", "総合練習の振り返り", "院試Agent")
    with connect() as db:
        result = counts(db, date.today())
    label(box, "今日の提出　" + "　".join(f"{k} {n}問" for k, n in result.items())
          if result else "今日の通常課題の提出はありません。")
    from .rounds import weak
    with connect() as db:
        groups = weak(db, date.today())
    if groups:
        label(box, "過去14日間に誤答または支援があった日数", 18, bold=True)
    for group, title, count in groups:
        button(frame(box), f"{title}　{count}日　この技能を練習",
               lambda key=group: show(app, Plan(focus=key)))
    from . import pairs, pair_ui
    with connect() as db:
        rows = pairs.records(db, date.today())
        today = [r for r in rows if r["day"] == str(date.today())]
        if today:
            both = sum(r["first"] and r["second"] for r in today)
            label(box, f"今日の二段階演習　両方正解 {both}/{len(today)}件")
        if rows:
            label(box, "これまでの初回成績", 18, bold=True)
        changed = pairs.changed(rows)
    for subject, (n, passed, missed) in pairs.first_pass(rows).items():
        label(box, f"{SUBJECTS[subject]}　二段階の初回通過 {passed}/{n}（{passed/n:.0%}）　後半だけ失点 {missed}")
    if changed:
        label(box, "条件を変えた後半だけ失点したテーマ", 18, bold=True)
    for key, seed in changed.items():
        button(frame(box), pairs.TOPICS[key].title, lambda k=key, n=seed: pair_ui.start(app, k, n))
    button(frame(box), "総合おまかせへ", lambda: show(app))
