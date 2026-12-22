from datetime import date

from kit.cli import command
from kit.db import connect

DAYS = "月火水木金土日"


def minutes(db, day):
    db.execute("CREATE TABLE IF NOT EXISTS budget(day TEXT PRIMARY KEY, mins INTEGER)")
    rows = dict(db.execute("SELECT * FROM budget"))
    return rows.get(DAYS[day.weekday()], rows.get("*", 30))


def set_time(db, value, days="*"):
    minutes(db, date.today())
    if not (0 <= value <= 1440) or not days or set(days) - set(DAYS + "*"):
        raise ValueError("曜日と時間（0〜1440分）を確認してください")
    db.executemany("INSERT OR REPLACE INTO budget VALUES(?,?)", [(d, value) for d in days])


def run(args):
    with connect() as db:
        if args.mins is not None:
            set_time(db, args.mins, args.days)
        for i, d in enumerate(DAYS):
            value = minutes(db, date(2024, 1, 1 + i))
            print(d, f"{value}分" if value else "休養日")


def register(group):
    p = command(group, "budget", "1日の学習時間（分）と曜日別の例外を設定", run)
    p.add_argument("mins", type=int, nargs="?")
    p.add_argument("days", default="*", nargs="?", help="例 土日")
