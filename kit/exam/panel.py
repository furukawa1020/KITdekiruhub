"""Desktop entry points for numerical exercises."""
from datetime import date

from kit.commands.subjects import SUBJECTS
from kit.db import connect
from kit.history import history
from . import TOPICS, parse, question, worked
from .plan import fresh
from .session import Practice, create, pending


def show(app):
    from kit.desktop import frame, button, label, entry, rule, SUB, PURPLE
    box = app.screen("科目を選ぶ", "院試の数値演習", "EXERCISES")
    label(box, "志望先の配分と苦手なテーマから選ぶ", 18, bold=True, pady=6)
    row = frame(box, pady=6)
    for minutes in (5, 10, 20):
        button(row, f"{minutes}分", lambda n=minutes: preview(app, n))
    button(row, "テーマ別の記録", lambda: progress(app))
    from . import timed
    button(row, "院試ミニ模試", lambda: timed.menu(app))
    with connect() as db:
        unfinished = pending(db, date.today())
    for run, (minutes, count) in unfinished.items():
        button(frame(box, pady=3), f"続きから　{minutes}分セット #{run}　残り{count}問",
               lambda k=run: resume(app, k))
    label(box, "中断したセットは今日中に再開できます。途中の入力内容は保存しません。", 15, SUB, pady=(6, 0))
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
    if isinstance(app.session, Practice):
        return
    with connect() as db:
        other = fresh(key, history(db))
    row = frame(box, pady=8)
    if other:
        button(row, "数値を変えて解く", lambda: app.single(other, "同じテーマの類題"))
    else:
        label(box, "新しい条件の候補が尽きました。別のテーマも選べます。", 15, SUB)
    button(row, "同じ問題に再挑戦", lambda: app.single(q, "解き直し"))
    button(frame(box), "院試の数値演習へ", lambda: show(app))


def preview(app, minutes):
    from kit.desktop import frame, button, label, rule, SUB, INK, GREEN, PURPLE
    from .plan import propose
    day = date.today()
    with connect() as db:
        picks = propose(db, day, minutes)
    box = app.screen("科目を選ぶ", f"{minutes}分の院試演習", "PLAN")
    if picks:
        total = sum(p.topic.minutes for p in picks)
        label(box, f"{len(picks)}問　目安 {total}分　時間を超えても解答できます。", 16, SUB)
        row = frame(box, pady=12)
        button(row, "このセットを始める", lambda: start(app, day, minutes, picks), INK, GREEN)
        button(row, "選び直す", lambda: show(app))
        for i, item in enumerate(picks, 1):
            topic = item.topic
            label(box, f"{i}　{SUBJECTS[topic.subject]}　{topic.title}　約{topic.minutes}分",
                  18, bold=True, pady=(12, 3))
            label(box, item.reason, 15, PURPLE)
        rule(box)
        label(box, "復習期日と前回の結果を優先し、志望先の配分や今日取り組んだ時間を反映します。", 15, SUB)
    else:
        label(box, "今の条件で追加できる問題はありません。志望先の設定を確認するか、科目から選べます。", 17, SUB)
        row = frame(box, pady=10)
        button(row, "科目から選ぶ", lambda: show(app))
        button(row, "志望先と時間", app.settings)


def start(app, day, minutes, picks):
    from .plan import propose
    if day != date.today():
        return preview(app, minutes)
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if picks != propose(db, day, minutes):
            run = None
        else:
            run = create(db, day, minutes, picks)
    if run is None:
        return preview(app, minutes)
    resume(app, run)


def resume(app, run):
    with connect() as db:
        app.session = Practice(db, run)
    app.next_question()


def recap(app):
    from kit.desktop import frame, button, label, SUB, INK, GREEN, PURPLE
    from kit.history import independent
    session = app.session
    with connect() as db:
        rows = [r for r in history(db) if r["mode"] == session.mode]
    box = app.screen("学習記録", "院試演習の結果", "REVIEW")
    passed = sum(map(independent, rows))
    missed = sum(not r["ok"] for r in rows)
    helped = len(rows)-passed-missed
    label(box, f"自力正解 {passed}問　支援ありで正解 {helped}問　誤答 {missed}問", 18, bold=True, pady=8)
    if len(rows) < len(session.items):
        label(box, "残りは当日中に「院試の数値演習」から再開できます。", 15, SUB)
    row = frame(box, pady=12)
    button(row, "院試の数値演習へ", lambda: show(app), INK, GREEN)
    button(row, "テーマ別の記録", lambda: progress(app))
    for r in rows:
        key, _ = parse(r["qid"])
        outcome = "自力正解" if independent(r) else "支援あり" if r["ok"] else "誤答"
        label(box, f"{TOPICS[key].title}　{outcome}　{r['seconds']}秒", 17,
              SUB if independent(r) else PURPLE, True, pady=(10, 4))
        if not independent(r):
            button(frame(box), "白紙から解き直す",
                   lambda qid=r["qid"]: app.single(question(qid), "セットの解き直し"))


def progress(app):
    from kit.desktop import frame, button, label, rule, SUB, PURPLE
    from kit.commands.review import schedule
    from .plan import attempts, report
    day = date.today()
    with connect() as db:
        rows = attempts(history(db), day)
    summaries = report(rows, day)
    due = schedule(rows)
    box = app.screen("学習記録", "院試のテーマ別記録", "EXERCISES")
    label(box, "初回は問題文ごとの最初の提出です。解き直しは誤答や支援の後、別の日に同じ問題を自力で解けた数です。", 15, SUB)
    label(box, "応用は、つまずいた後の別の日に同じテーマで初めて解いた別問題の成績です。", 15, SUB, pady=5)
    button(frame(box, pady=8), "院試の数値演習へ", lambda: show(app))
    if not rows:
        label(box, "まだ記録がありません。1問解くとここに表示されます。", 17, pady=12)
    for key, item in sorted(summaries.items(), key=lambda pair: pair[1].due or date.max):
        if not item.first:
            continue
        t = TOPICS[key]
        rule(box)
        label(box, f"{SUBJECTS[t.subject]}　{t.title}　復習日 {item.due}", 18, bold=True)
        transfers = f"{item.succeeded}/{item.transfers}" if item.transfers else "未測定"
        label(box, f"初回の自力正解 {item.passed}/{item.first}　解き直し成功 {item.recovered}問　応用 {transfers}",
              16, PURPLE, pady=7)
        row = frame(box)
        qid = next(k for k in due if parse(k)[0] == key and due[k] == item.due)
        button(row, "復習問題を開く", lambda k=qid: app.single(question(k), "記録から復習"))
        other = fresh(key, rows)
        if other:
            button(row, "別の数値で練習", lambda q=other: app.single(q, "記録から類題へ"))


def direct(app, key):
    with connect() as db:
        rows = history(db)
    q = fresh(key, rows)
    if not q:
        return topics(app, TOPICS[key].subject)
    app.single(q, TOPICS[key].title)
