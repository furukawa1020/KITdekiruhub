"""A desktop log for practice papers. The same rows are visible from the CLI."""
from datetime import date

from kit.db import connect


def records(db, school=None):
    db.execute("""CREATE TABLE IF NOT EXISTS papers(
        school TEXT, year TEXT, task TEXT, score INTEGER, maximum INTEGER, day TEXT)""")
    columns = {r[1] for r in db.execute("PRAGMA table_info(papers)")}
    if "minutes" not in columns:
        db.execute("ALTER TABLE papers ADD COLUMN minutes INTEGER")
    if school is None:
        return db.execute("SELECT rowid AS id,* FROM papers ORDER BY rowid").fetchall()
    return db.execute("SELECT rowid AS id,* FROM papers WHERE school=? ORDER BY rowid",
                      (school,)).fetchall()


def save(db, school, year, task, score, maximum, day=None, minutes=""):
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
    records(db, school)
    return db.execute("""INSERT INTO papers(school,year,task,score,maximum,day,minutes)
        VALUES(?,?,?,?,?,?,?)""", (school, year, task, score, maximum, str(day or date.today()),
                                  int(minutes) if minutes else None)).lastrowid


def latest(rows):
    return {(r["school"], r["year"], r["task"]): r for r in rows}


def annual(rows):
    totals = {}
    for (school, year, _), row in latest(rows).items():
        key = school, year
        score, possible = totals.get(key, (0, 0))
        totals[key] = score+row["score"], possible+row["maximum"]
    return totals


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
    note = label(box, "", 15, PURPLE)

    def submit():
        value = name.get().strip()
        try:
            with connect() as db:
                save(db, value, *(w.get() for w in fields), minutes=duration.get())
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
        controls = frame(box)
        button(controls, "解き直しを記録", lambda r=item: show(app, r["school"], r))
        button(controls, "得点の推移", lambda r=item: timeline(app, r))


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
