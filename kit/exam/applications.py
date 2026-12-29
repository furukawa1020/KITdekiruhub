"""Local application deadlines shared with the existing CLI."""
from datetime import date, timedelta

from kit.commands.deadlines import due
from kit.db import connect


def save(db, title, day, task_id=None):
    due(db)
    title = title.strip()
    if not title:
        raise ValueError("手続き名を入力してください。")
    try:
        stamp = date.fromisoformat(day.strip()).isoformat()
    except ValueError:
        raise ValueError("実在する日付を YYYY-MM-DD で入力してください。") from None
    if db.execute("SELECT 1 FROM tasks WHERE day=? AND title=? AND id<>?",
                  (stamp,title,task_id or -1)).fetchone():
        raise ValueError("同じ期限と名前の手続きが既にあります。")
    if task_id is not None:
        updated = db.execute("UPDATE tasks SET title=?,day=? WHERE id=?", (title,stamp,task_id))
        if not updated.rowcount:
            raise ValueError("対象の手続きが見つかりません。")
        return task_id
    return db.execute("INSERT INTO tasks(day,title) VALUES(?,?)", (stamp,title)).lastrowid


def list_tasks(db, completed=False):
    due(db)
    return db.execute("SELECT * FROM tasks WHERE done=? ORDER BY day,id",(completed,)).fetchall()


def toggle(app, item):
    with connect() as db:
        db.execute("UPDATE tasks SET done=? WHERE id=? AND done=?",
                   (not item["done"], item["id"], item["done"]))
    show(app, bool(item["done"]))


def show(app, completed=False):
    from kit.desktop import frame, button, label, rule, SUB, GREEN, INK
    box = app.screen("志望先と時間", "出願の手続き", "APPLICATIONS")
    label(box, "募集要項で日付を確認し、手続きごとに登録します。", 15, SUB)
    buttons = frame(box, pady=10)
    button(buttons, "期限を登録", lambda: form(app), INK, GREEN)
    button(buttons, "設定に戻る", app.settings)
    with connect() as db:
        entries = list_tasks(db, completed)
    button(buttons, "未完了を見る" if completed else "完了分を見る",
           lambda: show(app, not completed))
    label(box, f"{'完了済み' if completed else '未完了'}　{len(entries)}件", 17, bold=True)
    if not entries:
        label(box, "この条件の手続きはありません。", 16, SUB)
    for row in entries:
        rule(box)
        label(box, f"{row['day']}　{row['title']}", 17, bold=True)

        actions = frame(box, pady=5)
        button(actions, "未完了に戻す" if completed else "完了にする", lambda v=row: toggle(app,v))

        button(actions, "手続きを編集", lambda v=row: form(app,v))


def form(app, item=None):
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
    error = label(box, "", 15, PURPLE, pady=8)

    def submit():
        try:
            with connect() as db:
                db.execute("BEGIN IMMEDIATE")
                save(db,name.get(),day.get(),item["id"] if item else None)
        except ValueError as e:
            error.config(text=str(e))
            return
        show(app, bool(item and item["done"]))

    row = frame(box, pady=6)
    button(row, "手続きを保存", submit)
    button(row, "キャンセル", lambda: show(app))
    name.focus_set()
