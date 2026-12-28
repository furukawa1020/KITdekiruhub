"""A desktop log for practice papers. The same rows are visible from the CLI."""
from datetime import date, timedelta

from kit.db import connect
from kit.commands.subjects import SUBJECTS
from . import TOPICS

SUBJECT_MAP = {"未指定": ""}
SUBJECT_MAP.update({SUBJECTS[t.subject]: t.subject for t in TOPICS.values()})

CAUSES = ("未選択", "知識不足", "方針", "計算", "読み違い", "時間不足", "その他")



def records(db, school=None):
    db.execute("""CREATE TABLE IF NOT EXISTS papers(
        school TEXT, year TEXT, task TEXT, score INTEGER, maximum INTEGER, day TEXT)""")
    columns = {r[1] for r in db.execute("PRAGMA table_info(papers)")}
    if "minutes" not in columns:
        db.execute("ALTER TABLE papers ADD COLUMN minutes INTEGER")
    if "cause" not in columns:
        db.execute("ALTER TABLE papers ADD COLUMN cause TEXT")
    if "memo" not in columns:
        db.execute("ALTER TABLE papers ADD COLUMN memo TEXT")
    if "subject" not in columns:
        db.execute("ALTER TABLE papers ADD COLUMN subject TEXT")
    if school is None:
        return db.execute("SELECT rowid AS id,* FROM papers ORDER BY rowid").fetchall()
    return db.execute("SELECT rowid AS id,* FROM papers WHERE school=? ORDER BY rowid",
                      (school,)).fetchall()


def save(db, school, year, task, score, maximum, day=None, minutes="",
         cause="未選択", memo="", subject=""):
    school, year, task = (value.strip() for value in (school, year, task))
    if not school or not year or not task:
        raise ValueError("大学・年度・大問を入力してください。")
    try:
        score, maximum = int(score), int(maximum)
    except ValueError:
        raise ValueError("得点と満点は整数で入力してください。") from None
    if not 0 <= score <= maximum or not 1 <= maximum <= 100000:
        raise ValueError("満点は1〜100000、得点は0〜満点の範囲です。")
    minutes = str(minutes).strip()
    if minutes and (not minutes.isdecimal() or len(minutes) > 4 or not 1 <= int(minutes) <= 1440):
        raise ValueError("所要時間は1〜1440分の整数か空欄にしてください。")
    if subject not in SUBJECT_MAP.values():
        raise ValueError("関連する数値演習の科目を確認してください。")
    if cause not in CAUSES or len(memo) > 500:
        raise ValueError("原因を選択し、メモは500文字以内で入力してください。")
    records(db, school)
    return db.execute("""INSERT INTO papers(school,year,task,score,maximum,day,minutes,cause,memo,subject)
        VALUES(?,?,?,?,?,?,?,?,?,?)""", (school, year, task, score, maximum, str(day or date.today()),
                                  int(minutes) if minutes else None, cause, memo.strip(), subject)).lastrowid


def latest(rows):
    return {(r["school"], r["year"], r["task"]): r for r in rows}


def annual(rows):
    totals = {}
    for (school, year, _), row in latest(rows).items():
        key = school, year
        score, possible = totals.get(key, (0, 0))
        totals[key] = score+row["score"], possible+row["maximum"]
    return totals


def next_date(row):
    ratio = row["score"]/row["maximum"]
    gap = 1 if ratio < .5 else 3 if ratio < .8 else 7
    return date.fromisoformat(row["day"]) + timedelta(days=gap)


def due(rows, day):
    known = latest(r for r in rows if r["day"] <= str(day))
    return sorted((r for r in known.values() if next_date(r) <= day),
                  key=lambda r: (next_date(r), r["score"]/r["maximum"]))


def review(app, school=""):
    from kit.desktop import button, frame, label, PURPLE, SUB
    with connect() as db:
        queue = due(records(db, school or None), date.today())
    box = app.screen("学習記録", f"過去問の復習　{len(queue)}件", "PAST PAPERS")
    label(box, "前回50％未満は翌日、50〜80％未満は3日後、80％以上は7日後が目安です。", 15, SUB)
    button(frame(box, pady=8), "過去問に戻る", lambda: show(app, school))
    for item in queue:
        label(box, f"{item['school']}　{item['year']}　{item['task']}", 18, bold=True, pady=(12, 3))
        label(box, f"前回 {item['score']}/{item['maximum']} 点　復習日 {next_date(item)}", 15, PURPLE)
        if item["memo"]:
            label(box, "次に試すこと　" + item["memo"], 16)
        button(frame(box, pady=5), "解き直しを記録", lambda r=item: show(app, r["school"], r))


def show(app, school="", retry=None):
    from kit.desktop import frame, button, label, entry, INK, GREEN, SUB, PURPLE
    box = app.screen("学習記録", "過去問の記録", "PAST PAPERS")
    label(box, "手元の過去問を採点したら、大問ごとに記録します。", 15, SUB)
    label(box, "大学・専攻", 15, bold=True, pady=(10, 2))
    name = entry(frame(box), school, fill="x", expand=True)
    row = frame(box, pady=8)
    fields = []
    for title, width in (("年度", 6), ("大問", 8), ("得点", 5), ("満点", 5)):
        label(row, title, 14, SUB, side="left", padx=(0, 3))
        fields.append(entry(row, "", width=width, padx=(0, 8)))
    if retry:
        for w, key in zip(fields, ("year", "task", "score", "maximum")):
            if key != "score":
                w.insert(0, str(retry[key]))
        fields[2].focus_set()
    timing = frame(box, pady=4)
    duration = entry(timing, width=6)
    label(timing, " 分　所要時間（任意）", 14, SUB, padx=8)
    from tkinter import ttk
    detail = frame(box, pady=4)
    label(detail, "失点原因", 14, SUB, side="left", padx=(0, 5))
    cause = ttk.Combobox(detail, state="readonly", values=CAUSES, width=10)
    cause.current(0)
    cause.pack(side="left")
    label(detail, "関連科目", 14, SUB, side="left", padx=(10, 5))
    subject = ttk.Combobox(detail, state="readonly", values=list(SUBJECT_MAP), width=19)
    subject.set(SUBJECTS.get(retry["subject"], "未指定") if retry else "未指定")
    subject.pack(side="left")
    label(box, "次に試すこと（任意）", 14, SUB, pady=3)
    memo = entry(frame(box), fill="x", expand=True)
    note = label(box, "", 15, PURPLE)

    def submit():
        value = name.get().strip()
        try:
            with connect() as db:
                save(db, value, *(w.get() for w in fields), minutes=duration.get(),
                     cause=cause.get(), memo=memo.get(), subject=SUBJECT_MAP[subject.get()])
        except ValueError as exc:
            note.configure(text=str(exc))
            return
        show(app, value)

    actions = frame(box, pady=5)
    button(actions, "得点を記録", submit, INK, GREEN)
    button(actions, "大学で絞る", lambda: show(app, name.get().strip()))
    button(actions, "全大学", lambda: show(app))
    from kit.commands.targets import active
    with connect() as db:
        rows = records(db, school or None)
        names = dict.fromkeys([s for s, _ in active(db)] + [r["school"] for r in records(db)])
    queue = due(rows, date.today())
    button(frame(box, pady=5), f"過去問の復習　{len(queue)}件", lambda: review(app, school))
    if names:
        label(box, "大学を選択", 15, SUB, pady=5)
        for value in names:
            b = button(frame(box, pady=2), value, lambda n=value: show(app, n))
            b.configure(wraplength=405, anchor="w", justify="left")
    if rows:
        label(box, "年度別の合計　各大問の直近の得点", 17, bold=True, pady=10)
        for (school_name, year), (score, maximum) in sorted(annual(rows).items(), reverse=True):
            label(box, f"{school_name}　{year}　{score}/{maximum} 点　{score/maximum:.1%}", 16, PURPLE)
        label(box, "大問別の最新記録", 17, bold=True, pady=10)
    for item in sorted(latest(rows).values(), key=lambda r: r["score"]/r["maximum"]):
        label(box, f"{item['school']}　{item['year']}　{item['task']}　{item['score']}/{item['maximum']} 点",
              16, bold=True, pady=(10, 4))
        label(box, f"次の復習　{next_date(item)}", 14, SUB)
        controls = frame(box)
        button(controls, "解き直しを記録", lambda r=item: show(app, r["school"], r))
        button(controls, "得点の推移", lambda r=item: timeline(app, r))
        if item["subject"] in SUBJECTS:
            from . import panel
            button(frame(box, pady=3), SUBJECTS[item["subject"]] + "を練習",
                   lambda s=item["subject"]: panel.topics(app, s))


def timeline(app, item):
    from kit.desktop import frame, button, label, SUB, PURPLE
    school = item["school"]
    with connect() as db:
        rows = [r for r in records(db, school) if r["year"] == item["year"] and r["task"] == item["task"]]
    box = app.screen("学習記録", "得点の推移", "PAST PAPERS")
    label(box, f"{school}　{item['year']}　{item['task']}", 17, SUB)
    first = rows[0]["score"]/rows[0]["maximum"]
    button(frame(box, pady=10), "過去問に戻る", lambda: show(app, school))
    for i, r in enumerate(rows, 1):
        rate = r["score"]/r["maximum"]
        diff = "初回" if i == 1 else f"初回比 {(rate-first)*100:+.1f}ポイント"
        label(box, f"{i}回目　{r['day']}　{r['score']}/{r['maximum']} 点　{rate:.1%}", 17, bold=True, pady=(10, 2))
        label(box, diff, 15, PURPLE)
        label(box, f"所要時間 {r['minutes']}分" if r["minutes"] else "所要時間 未記録", 15, SUB)
        if r["cause"] and r["cause"] != CAUSES[0]:
            label(box, "失点原因　" + r["cause"], 15, PURPLE)
        if r["memo"]:
            label(box, "次に試すこと　" + r["memo"], 16)
