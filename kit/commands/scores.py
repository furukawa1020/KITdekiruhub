from datetime import date
from math import isfinite

from kit.cli import command
from kit.db import connect


def load(db, scale):
    db.execute("CREATE TABLE IF NOT EXISTS scores(scale TEXT, day TEXT, value REAL)")
    db.execute("CREATE TABLE IF NOT EXISTS goals(scale TEXT PRIMARY KEY, value REAL)")
    rows = db.execute("SELECT day,value FROM scores WHERE scale=? ORDER BY day,rowid",
                      (scale,)).fetchall()
    return rows, dict(db.execute("SELECT * FROM goals")).get(scale)


def update(db, scale, score=None, goal=None, day=None):
    if not scale.strip():
        raise ValueError("試験名と尺度を入力してください。")
    for x in (goal, score):
        if x is not None and (not isfinite(x) or x < 0):
            raise ValueError("点数は0以上の数値で入力してください")
    stamp = date.fromisoformat(day) if day else date.today()
    load(db, scale)
    if goal is not None:
        db.execute("INSERT OR REPLACE INTO goals VALUES(?,?)", (scale, goal))
    if score is not None:
        db.execute("INSERT INTO scores VALUES(?,?,?)", (scale, str(stamp), score))
    return load(db, scale)


def run(args):
    with connect() as db:
        rows, goal = update(db, args.scale, args.score, args.goal, args.date)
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
