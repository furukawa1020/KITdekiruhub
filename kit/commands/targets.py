from datetime import date

from kit.cli import command
from kit.db import connect


def targets(db):
    db.execute("CREATE TABLE IF NOT EXISTS targets(name TEXT PRIMARY KEY, exam TEXT)")
    return db.execute("SELECT * FROM targets ORDER BY exam IS NULL, exam, name").fetchall()


def save(db, name, exam=None):
    targets(db)
    if not name.strip():
        raise ValueError("志望先の名前が必要です")
    day = date.fromisoformat(exam).isoformat() if exam else None
    db.execute("INSERT INTO targets VALUES(?,?) ON CONFLICT(name) DO UPDATE SET exam=excluded.exam",
               (name, day))


def show(db, today):
    rows = targets(db)
    for name, exam in rows:
        label = "日程未定"
        if exam:
            diff = (date.fromisoformat(exam) - today).days
            label = f"{exam}  " + (f"あと{diff}日" if diff > 0 else "当日" if not diff else "終了")
        print(f"{name}  {label}")
    if not rows:
        print("target 志望先 [YYYY-MM-DD] で登録できます。")


def run(args):
    with connect() as db:
        if args.name is not None:
            save(db, args.name, args.exam)
        show(db, date.today())


def register(group):
    p = command(group, "target", "志望先と試験日の一覧・登録（日付省略で未定）", run)
    p.add_argument("name", nargs="?")
    p.add_argument("exam", nargs="?", metavar="YYYY-MM-DD")


def paused(db):
    db.execute("CREATE TABLE IF NOT EXISTS paused(name TEXT PRIMARY KEY)")
    return {row[0] for row in db.execute("SELECT name FROM paused")}


def active(db):
    inactive = paused(db)
    return [row for row in targets(db) if row["name"] not in inactive]
