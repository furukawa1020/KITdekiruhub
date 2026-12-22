from datetime import date
from math import isfinite

from kit.cli import command
from kit.db import connect


def run(args):
    with connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS scores(scale TEXT, day TEXT, value REAL)")
        db.execute("CREATE TABLE IF NOT EXISTS goals(scale TEXT PRIMARY KEY, value REAL)")
        for x in (args.goal, args.score):
            if x is not None and (not isfinite(x) or x < 0):
                raise ValueError("点数は0以上の数値で入力してください")
        if args.goal is not None:
            db.execute("INSERT OR REPLACE INTO goals VALUES(?,?)", (args.scale, args.goal))
        if args.score is not None:
            day = date.fromisoformat(args.date) if args.date else date.today()
            db.execute("INSERT INTO scores VALUES(?,?,?)", (args.scale, str(day), args.score))
        rows = db.execute("SELECT day,value FROM scores WHERE scale=? ORDER BY day,rowid",
                          (args.scale,)).fetchall()
        goal = dict(db.execute("SELECT * FROM goals")).get(args.scale)
        print(args.scale, "目標", goal if goal is not None else "未設定")
        for day, score in rows:
            print(day, f"{score:g}")
        if len(rows) > 1:
            print(f"前回比 {rows[-1][1] - rows[-2][1]:+g}")
        if rows and goal is not None:
            print(f"目標まで {max(0, goal - rows[-1][1]):g}")


def register(group):
    p = command(group, "scores", "英語の実測スコアと目標。試験・尺度ごとに別名を使用", run)
    p.add_argument("scale", help="例 TOEIC-LR, TOEFL-120, TOEFL-6")
    p.add_argument("score", type=float, nargs="?")
    p.add_argument("--goal", type=float)
    p.add_argument("--date", metavar="YYYY-MM-DD")
