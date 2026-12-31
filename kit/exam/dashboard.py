"""Desktop controls for the local entrance-exam agent."""
from dataclasses import replace
from datetime import date

from kit.commands.subjects import SUBJECTS
from kit.db import connect
from . import TOPICS, parse
from .pilot import Goal, Route, available, plan


def shortcut(app, box, day):
    from kit.desktop import button, frame, label, INK, GREEN, SUB
    from .pilot import rest
    with connect() as db:
        picks = plan(db, day)
        resting = rest(db, day)
        from .rounds import pending
        paused = pending(db, day)
    row = frame(box, pady=(12, 0))
    button(row, "院試Agent", lambda: show(app), INK, GREEN)
    from . import tutor
    button(row, "総合おまかせ", lambda: tutor.show(app))
    navigation = frame(box, pady=5)
    if paused:
        button(navigation, f"総合の続き　{len(paused)}問", lambda: tutor.show(app))
    from . import pair_ui
    button(navigation, "二段階演習", lambda: pair_ui.browse(app))
    button(navigation, "総合の振り返り", lambda: tutor.summary(app))
    if picks:
        first = picks[0]
        button(row, f"1問開始　{first.topic.title}（約{first.topic.minutes}分）",
               lambda: start(app, day, Goal(), first))
        label(box, first.reason, 15, SUB, pady=3)
    elif resting:
        label(box, "今日は院試Agentを休止しています。", 15, SUB)


def show(app, goal=Goal()):
    from kit.desktop import button, frame, label, INK, GREEN, SUB, PALE
    day = date.today()
    with connect() as db:
        picks = plan(db, day, goal)
        limit = available(db, day, goal)
        from .pilot import shares
        subjects = shares(db, day)
    box = app.screen("今日の提案", "院試Agent", "NEXT")
    label(box, f"空き時間 {goal.minutes}分　今回使える時間 {limit}分", 16, SUB)
    times = frame(box, pady=6)
    for minutes in (5, 10, 20, 30):
        button(times, f"{minutes}分", lambda n=minutes: show(app, replace(goal, minutes=n)))
    from tkinter import ttk
    options = [""] + [key for key in SUBJECTS if key in subjects or key == goal.subject]
    controls = frame(box, pady=6)
    select = ttk.Combobox(controls, state="readonly", width=18,
                          values=[SUBJECTS.get(k, "全科目") for k in options])
    select.current(options.index(goal.subject))
    select.pack(side="left", padx=(0, 10))
    select.bind("<<ComboboxSelected>>",
                lambda event: show(app, replace(goal, subject=options[select.current()])))
    for kind, title in (("auto", "自動"), ("review", "復習だけ"), ("new", "初見だけ")):
        button(controls, title, lambda k=kind: show(app, replace(goal, kind=k)),
               GREEN if goal.kind == kind else PALE)
    from .pilot import pending, resume

    def reopen(number):
        with connect() as db:
            app.session = resume(db, number)
        app.next_question()

    with connect() as db:
        saved = pending(db, day)
    for r in saved:
        topic = TOPICS[parse(r["qid"])[0]]
        button(frame(box, pady=4), f"続きから　{topic.title}（約{topic.minutes}分）",
               lambda number=r["id"]: reopen(number))
    from . import lessons
    with connect() as db:
        incomplete = lessons.unfinished(db)
    for qid in incomplete:
        title = TOPICS[parse(qid)[0]].title
        button(frame(box, pady=4), f"途中式の続き　{title}　{qid}", lambda k=qid: lessons.show(app, k))
    if picks:
        first = picks[0]
        total = sum(p.topic.minutes for p in picks)
        label(box, f"予定 {len(picks)}問　合計約{total}分", 18, bold=True, pady=6)
        button(frame(box, pady=10), "この1問を始める",
               lambda: start(app, day, goal, first), INK, GREEN)

        def skip():
            from .pilot import defer
            with connect() as db:
                defer(db, day, parse(first.qid)[0])
            show(app, goal)

        button(frame(box), "先頭のテーマを今日は保留", skip)
        for item in picks:
            topic = item.topic
            label(box, f"{SUBJECTS[topic.subject]}　{topic.title}　約{topic.minutes}分",
                  18, bold=True, pady=(8, 2))
            label(box, item.reason, 15, SUB)
    else:
        from .pilot import explain_stop
        with connect() as db:
            label(box, explain_stop(db, day, goal), 16, SUB)
        button(frame(box, pady=5), "志望先と時間を確認", app.settings)
    from .pilot import holds, restore

    def undo(key):
        with connect() as db:
            restore(db, day, key)
        show(app, goal)

    with connect() as db:
        deferred = holds(db, day)
    resting = "*" in deferred

    def toggle():
        from .pilot import rest
        with connect() as db:
            rest(db, day, not resting)
        show(app, goal)

    button(frame(box, pady=6), "今日の休止を解除" if resting else "今日は院試を休む", toggle)
    for key in sorted(deferred & TOPICS.keys()):
        button(frame(box, pady=3), f"保留を解除　{TOPICS[key].title}", lambda k=key: undo(k))
    from .snapshot import countdown
    with connect() as db:
        for name, when in countdown(db, day):
            label(box, f"{name}　{when}", 15, SUB, pady=3)
    button(frame(box, pady=6), "学習の偏りと復習予定", lambda: report(app, goal))
    button(frame(box, pady=6), "今日の院試Agentの結果", lambda: summary(app))
    button(frame(box, pady=12), "ホームに戻る", app.home)


def start(app, day, goal, item, *, manual=False):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        from .snapshot import untried
        current = untried(db, date.today(), goal) if manual else plan(db, date.today(), goal)[:1]
        valid = day == date.today() and item in current
        if valid:
            app.session = Route(db, goal, item)
    if not valid:
        return show(app, goal)
    app.next_question()


def follow(app, box, session, ok):
    from kit.desktop import button, frame, label, INK, GREEN, SUB
    goal = session.next_goal()
    day = date.today()
    with connect() as db:
        picks = plan(db, day, goal) if goal and session.day == day else []
    row = frame(box, pady=8)
    if picks:
        first = picks[0]
        button(row, f"次へ　{first.topic.title}（約{first.topic.minutes}分）",
               lambda: start(app, day, goal, first), INK, GREEN)
        button(row, "再計画を見る", lambda: show(app, goal))
        label(box, first.reason, 15, SUB)
    else:
        label(box, "今回の枠で解ける問題はここまでです。", 16, SUB)
    if not ok or session.helped:
        from . import notebook
        from . import lessons
        button(frame(box, pady=6), "途中式を確かめる",
               lambda: lessons.show(app, session.problem.id, goal.minutes if goal else 0))
        button(frame(box, pady=6), "失点の原因を記録",
               lambda: notebook.edit(app, session.problem.id,
                                     lambda: show(app, goal) if goal else app.home()))
    button(frame(box, pady=8), "ここで終了", lambda: summary(app))


def report(app, goal):
    from kit.desktop import button, frame, label, rule, SUB
    from . import snapshot
    day = date.today()
    box = app.screen("学習記録", "院試Agentの記録", "PROGRESS")
    button(frame(box, pady=8), "計画に戻る", lambda: show(app, goal))
    with connect() as db:
        fixed, open_count = snapshot.recoveries(db, day)
        label(box, f"累計　後日自力で回復 {fixed}問　現在の未解消 {open_count}問", 17, bold=True)
        now, before = snapshot.first_attempts(db, day)
        label(box, f"初回の自力正解　直近7日 {now}　前の7日 {before}", 17, bold=True)
        rule(box)
        button(frame(box, pady=6), "復習予定をカレンダーに保存", lambda: export(app))
        label(box, "今後7日の復習　期限超過は今日に集計", 18, bold=True)
        for stamp, count, cost, capacity in snapshot.forecast(db, day):
            state = "休止・空きなし" if not capacity else f"使える時間 {capacity}分"
            over = f"　{cost-capacity}分超過" if cost > capacity else ""
            label(box, f"{stamp}　{count}問・約{cost}分　{state}{over}", 15, SUB)
        rule(box)
        label(box, "直近7日の数値演習　目標配分と実績", 18, bold=True)
        for subject, weight, minutes, gap in snapshot.balance(db, day):
            line = f"{SUBJECTS[subject]}　目標 {weight:.0%}　実績 {minutes}分"
            if gap >= 0.05:
                line += f"　不足 {gap:.1f}分"
            label(box, line, 16, SUB, pady=3)
        rule(box)
        label(box, "時間内に始められる未提出テーマ", 18, bold=True)
        fresh_goal = replace(goal, kind="new")
        options = snapshot.untried(db, day, fresh_goal)
        if not options:
            label(box, "この条件で始められる未提出テーマはありません。", 15, SUB)
        for item in options:
            title = f"{SUBJECTS[item.topic.subject]}　{item.topic.title}　約{item.topic.minutes}分"
            button(frame(box, pady=3), title,
                   lambda p=item: start(app, day, fresh_goal, p, manual=True))


def export(app):
    from tkinter import filedialog, messagebox
    from pathlib import Path
    from .snapshot import calendar
    with connect() as db:
        content = calendar(db, date.today())
    if "BEGIN:VEVENT" not in content:
        return messagebox.showinfo("院試Agent", "7日以内の復習予定はありません。", parent=app.root)
    path = filedialog.asksaveasfilename(parent=app.root, defaultextension=".ics",
                                        initialfile="KIT-reviews.ics")
    if path:
        try:
            with Path(path).open("xb") as out:
                out.write(content.encode("utf-8"))
        except OSError as exc:
            return messagebox.showerror("保存できません", str(exc), parent=app.root)
        messagebox.showinfo("院試Agent", "保存しました。予定は自動更新されません。", parent=app.root)


def summary(app):
    from kit.desktop import button, frame, label, SUB
    from .snapshot import today
    with connect() as db:
        passed, helped, failed, seconds = today(db, date.today())
    box = app.screen("学習記録", "今日の院試Agent", "RECAP")
    label(box, f"自力正解 {passed}問　支援あり {helped}問　誤答 {failed}問", 19, bold=True)
    label(box, f"採点した問題の合計　{seconds//60}分{seconds%60}秒", 16, SUB, pady=9)
    row = frame(box, pady=10)
    button(row, "学習の偏りと復習予定", lambda: report(app, Goal()))
    button(row, "ホームに戻る", app.home)
