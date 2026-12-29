"""Local application deadlines shared with the existing CLI."""
from datetime import date, timedelta

from kit.commands.deadlines import due
from kit.db import connect


METHODS = ("未指定","オンライン","郵送","持参","その他")


def details(db):
    db.execute("""CREATE TABLE IF NOT EXISTS application_details(
        task_id INTEGER PRIMARY KEY REFERENCES tasks(id), school TEXT NOT NULL)""")


    columns = {r[1] for r in db.execute("PRAGMA table_info(application_details)")}
    if "method" not in columns:
        db.execute("ALTER TABLE application_details ADD COLUMN method TEXT")
    if "memo" not in columns:
        db.execute("ALTER TABLE application_details ADD COLUMN memo TEXT")


def save(db, title, day, task_id=None, school="", method="未指定", memo=""):
    due(db)
    title = title.strip()
    if method not in METHODS or len(memo)>500:
        raise ValueError("提出方法を選び、メモは500字以内にしてください。")
    if not title:
        raise ValueError("手続き名を入力してください。")
    try:
        stamp = date.fromisoformat(day.strip()).isoformat()
    except ValueError:
        raise ValueError("実在する日付を YYYY-MM-DD で入力してください。") from None
    details(db)
    if db.execute("""SELECT 1 FROM tasks LEFT JOIN application_details ON task_id=id
                     WHERE day=? AND title=? AND id<>? AND COALESCE(school,'')=?""",
                  (stamp,title,task_id or -1,school)).fetchone():
        raise ValueError("同じ期限と名前の手続きが既にあります。")
    if task_id is not None:
        updated = db.execute("UPDATE tasks SET title=?,day=? WHERE id=?", (title,stamp,task_id))
        if not updated.rowcount:
            raise ValueError("対象の手続きが見つかりません。")
    else:
        task_id = db.execute("INSERT INTO tasks(day,title) VALUES(?,?)", (stamp,title)).lastrowid
    db.execute("""INSERT INTO application_details(task_id,school,method,memo)
                  VALUES(?,?,?,?) ON CONFLICT(task_id) DO UPDATE SET school=excluded.school,
                  method=excluded.method, memo=excluded.memo""",
               (task_id,school,method,memo.strip()))
    return task_id


def list_tasks(db, completed=False, school=None):
    due(db)
    details(db)
    rows = db.execute("""SELECT tasks.*, COALESCE(school,'') AS school,
                         COALESCE(method,'未指定') AS method, COALESCE(memo,'') AS memo FROM tasks
                         LEFT JOIN application_details ON task_id=id WHERE done=?
                         ORDER BY day,id""",(completed,)).fetchall()
    return [row for row in rows if school is None or row["school"]==school]


def schools(db):
    from kit.commands.targets import targets
    details(db)
    return sorted({name for name,_ in targets(db)} |
                  {r[0] for r in db.execute("SELECT DISTINCT school FROM application_details WHERE school<>''")})


def toggle(app, item, school, soon):
    with connect() as db:
        db.execute("UPDATE tasks SET done=? WHERE id=? AND done=?",
                   (not item["done"], item["id"], item["done"]))
    show(app, bool(item["done"]), school, soon)


def urgency(stamp, today):
    days = (date.fromisoformat(stamp)-today).days
    if days<0:
        return "期限超過", f"{-days}日経過"
    if not days:
        return "本日", "今日が期限"
    return ("7日以内" if days<=7 else "8日以降"), f"あと{days}日"


def show(app, completed=False, school=None, soon=False):
    from kit.desktop import frame, button, label, rule, SUB, GREEN, INK
    box = app.screen("志望先と時間", "出願の手続き", "APPLICATIONS")
    label(box, "募集要項で日付を確認し、手続きごとに登録します。", 15, SUB)
    buttons = frame(box, pady=10)
    button(buttons, "期限を登録", lambda: form(app, default=school), INK, GREEN)
    button(buttons, "設定に戻る", app.settings)
    with connect() as db:
        entries = list_tasks(db, completed, school)
        options = [None,"",*schools(db)]
    if soon and not completed:
        entries = [r for r in entries if urgency(r["day"],date.today())[0]!="8日以降"]
        button(frame(box,pady=4), "全期間に戻す", lambda: show(app,school=school))
    from tkinter import ttk
    combo = ttk.Combobox(box, state="readonly", width=40,
                         values=["すべての手続き","共通",*options[2:]])
    combo.current(options.index(school) if school in options else 0)
    combo.pack(anchor="w", pady=5)
    combo.bind("<<ComboboxSelected>>", lambda e: show(app,completed,options[combo.current()],soon))
    button(buttons, "未完了を見る" if completed else "完了分を見る",
           lambda: show(app, not completed, school))
    label(box, f"{'完了済み' if completed else '未完了'}　{len(entries)}件", 17, bold=True)
    if entries and not completed:
        button(frame(box, pady=6), "表示中の期限をカレンダー用に保存",
               lambda: export(app, entries))
        label(box, "未完了の手続き名と日付を保存します。予定は自動で同期されません。", 14, SUB)
    if not entries:
        label(box, "この条件の手続きはありません。", 16, SUB)
    heading = None
    today = date.today()
    for row in entries:
        rule(box)
        if not completed:
            section, distance = urgency(row["day"], today)
            if heading != section:
                label(box, section, 18, bold=True, pady=4)
                heading = section
            label(box, distance, 15, SUB)
        label(box, f"{row['day']}　{row['title']}", 17, bold=True)

        label(box, row["school"] or "共通", 15, SUB)
        if row["method"] != "未指定":
            label(box, "提出方法　"+row["method"], 15, SUB)
        if row["memo"]:
            label(box, row["memo"], 16)
        actions = frame(box, pady=5)
        button(actions, "未完了に戻す" if completed else "完了にする", lambda v=row: toggle(app,v,school,soon))

        button(actions, "手続きを編集", lambda v=row: form(app,v))


def prepare(db, school, days):
    from kit.commands.targets import targets
    stamp = dict(targets(db)).get(school)
    if not stamp:
        raise ValueError("試験日を登録済みの志望先を選んでください。")
    if not days.isdecimal() or len(days)>3:
        raise ValueError("0〜999の整数で入力してください。")
    try:
        return date.fromisoformat(stamp)-timedelta(days=int(days))
    except OverflowError:
        raise ValueError("計算できる日付の範囲を超えています。") from None


def form(app, item=None, default=None):
    from kit.desktop import frame, button, label, entry, SUB, PURPLE
    box = app.screen("志望先と時間", "期限を入力", "APPLICATIONS")
    app.busy = True
    label(box, "手続き名", 16, bold=True, pady=6)
    name = entry(frame(box), expand=True, fill="x")
    label(box, "期限日（YYYY-MM-DD）", 16, bold=True, pady=6)
    day = entry(frame(box), width=16)
    if item is not None:
        name.insert(0,item["title"])
        day.insert(0,item["day"])
    from tkinter import ttk
    with connect() as db:
        options = ["",*schools(db)]
    label(box, "志望先（設定に登録済みの大学から選択）", 15, SUB, pady=5)
    school = ttk.Combobox(box, state="readonly", values=["共通",*options[1:]], width=40)
    school.current(options.index(item["school"] if item else default or ""))
    school.pack(anchor="w")
    label(box, "準備日の目安を計算（募集要項の締切とは別です）", 15, SUB, pady=6)
    calc = frame(box)
    days = entry(calc, "14", width=5, padx=(0,5))

    def compute():
        try:
            with connect() as db:
                result = prepare(db,options[school.current()],days.get().strip())
        except ValueError as exc:
            error.config(text=str(exc))
            return
        day.delete(0,"end")
        day.insert(0,str(result))
        error.config(text=f"準備日を {result} に設定しました。内容を確認して保存してください。")

    button(calc, "日前を期限欄に入れる", compute)
    label(box, "提出方法と確認メモ（任意・500字まで）", 15, SUB, pady=5)
    method = ttk.Combobox(box, state="readonly", values=METHODS, width=16)
    method.set(item["method"] if item else METHODS[0])
    method.pack(anchor="w")
    memo = entry(frame(box, pady=5), item["memo"] if item else "", expand=True, fill="x")
    error = label(box, "", 15, PURPLE, pady=8)

    def submit():
        try:
            with connect() as db:
                db.execute("BEGIN IMMEDIATE")
                save(db,name.get(),day.get(),item["id"] if item else None,
                     options[school.current()],method.get(),memo.get())
        except ValueError as e:
            error.config(text=str(e))
            return
        show(app, bool(item and item["done"]))

    row = frame(box, pady=6)
    button(row, "手続きを保存", submit)
    button(row, "キャンセル", lambda: show(app))
    name.focus_set()


def calendar(entries):
    from datetime import datetime, timezone
    from uuid import NAMESPACE_URL, uuid5
    from kit.commands.calendar import escape, fold
    lines = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//KIT//Applications//JA"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for task in entries:
        if task["done"]:
            continue
        uid = uuid5(NAMESPACE_URL, f"kit-study/task/{task['id']}")
        start = task["day"].replace("-","")
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}@kit.local", f"DTSTAMP:{stamp}",
                      "DTSTART;VALUE=DATE:"+start, "DURATION:P1D",
                      "SUMMARY:"+escape(task["title"]), "BEGIN:VALARM", "ACTION:DISPLAY",
                      "TRIGGER:-P1D", "DESCRIPTION:明日が手続きの期限です",
                      "END:VALARM", "END:VEVENT"])
    return "\r\n".join(map(fold,lines))+"\r\n"


def export(app, entries):
    from tkinter import filedialog, messagebox
    path = filedialog.asksaveasfilename(parent=app.root, defaultextension=".ics",
                                        initialfile="KIT-deadlines.ics",
                                        filetypes=[("iCalendar","*.ics")])
    if path:
        content = calendar(entries).encode("utf-8")
        try:
            with open(path,"xb") as target:
                target.write(content)
        except FileExistsError:
            messagebox.showwarning("KIT","同名ファイルがあります。別の名前で保存してください。",parent=app.root)
            return
        messagebox.showinfo("KIT","カレンダーに読み込んで通知設定をご確認ください。",parent=app.root)
