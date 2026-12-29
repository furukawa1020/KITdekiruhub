"""Local application deadlines shared with the existing CLI."""
from datetime import date, timedelta

from kit.commands.deadlines import due
from kit.db import connect


def save(db, title, day):
    due(db)
    title = title.strip()
    if not title:
        raise ValueError("手続き名を入力してください。")
    try:
        stamp = date.fromisoformat(day.strip()).isoformat()
    except ValueError:
        raise ValueError("実在する日付を YYYY-MM-DD で入力してください。") from None
    return db.execute("INSERT INTO tasks(day,title) VALUES(?,?)", (stamp,title)).lastrowid


def show(app):
    from kit.desktop import frame, button, label, rule, SUB, GREEN, INK
    box = app.screen("志望先と時間", "出願の手続き", "APPLICATIONS")
    label(box, "募集要項で日付を確認し、手続きごとに登録します。", 15, SUB)
    buttons = frame(box, pady=10)
    button(buttons, "期限を登録", lambda: form(app), INK, GREEN)
    button(buttons, "設定に戻る", app.settings)
    with connect() as db:
        entries = due(db)
    if not entries:
        label(box, "この条件の手続きはありません。", 16, SUB)
    for row in entries:
        rule(box)
        label(box, f"{row['day']}　{row['title']}", 17, bold=True)


def form(app):
    from kit.desktop import frame, button, label, entry, SUB, PURPLE
    box = app.screen("志望先と時間", "期限を入力", "APPLICATIONS")
    app.busy = True
    label(box, "手続き名", 16, bold=True, pady=6)
    name = entry(frame(box), expand=True, fill="x")
    label(box, "期限日（YYYY-MM-DD）", 16, bold=True, pady=6)
    day = entry(frame(box), width=16)
    error = label(box, "", 15, PURPLE, pady=8)

    def submit():
        try:
            with connect() as db:
                save(db,name.get(),day.get())
        except ValueError as e:
            error.config(text=str(e))
            return
        show(app)

    row = frame(box, pady=6)
    button(row, "手続きを保存", submit)
    button(row, "キャンセル", lambda: show(app))
    name.focus_set()
