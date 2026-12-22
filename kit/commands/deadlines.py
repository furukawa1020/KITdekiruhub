from datetime import date

from kit.cli import command
from kit.db import connect


def due(db):
    db.execute("""CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY, day TEXT, title TEXT, done INTEGER DEFAULT 0)""")
    return db.execute("SELECT * FROM tasks WHERE done=0 ORDER BY day,id").fetchall()


def show(db, today, until=None):
    for num, day, title, _ in due(db):
        deadline = date.fromisoformat(day)
        if until and deadline > until:
            continue
        left = (deadline - today).days
        badge = "期限超過" if left < 0 else "本日" if not left else f"残り{left}日"
        print(f"#{num} {day} {badge}  {title}")


def run(args):
    with connect() as db:
        due(db)
        if args.done is not None:
            if args.day or args.title or not db.execute(
                    "UPDATE tasks SET done=1 WHERE id=? AND done=0", (args.done,)).rowcount:
                raise ValueError("未完了の番号だけを指定してください")
            print(f"完了 #{args.done}")
        elif args.day:
            if not args.title or not args.title.strip():
                raise ValueError("手続き名が必要です")
            day = date.fromisoformat(args.day).isoformat()
            db.execute("INSERT INTO tasks(day,title) VALUES(?,?)", (day, args.title))
        show(db, date.today())


def register(group):
    p = command(group, "deadline", "手続きの期限を登録・一覧表示・完了", run)
    p.add_argument("day", nargs="?", metavar="YYYY-MM-DD")
    p.add_argument("title", nargs="?")
    p.add_argument("--done", type=int)
