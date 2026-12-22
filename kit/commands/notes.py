from collections import Counter

from kit.cli import command
from kit.db import connect
from kit.history import history, independent

CAUSES = ["知識", "計算", "読解", "時間", "実装", "その他"]


def run(args):
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS notes(
            attempt INTEGER PRIMARY KEY, cause TEXT, note TEXT)""")
        rows = history(db)
        errors = {r["id"]: r for r in rows if not independent(r)}
        if args.number is not None:
            if args.number not in errors or not args.cause:
                raise ValueError("表示された番号と原因を指定してください")
            note = input("次に確認すること > ").strip()
            db.execute("INSERT OR REPLACE INTO notes VALUES(?,?,?)", (args.number, args.cause, note))
        notes = {n: (c, t) for n, c, t in db.execute("SELECT * FROM notes")}
        latest = {row["qid"]: row["id"] for row in rows}
        counts = Counter()
        for number, row in reversed(errors.items()):
            cause, note = notes.get(number, ("未分類", ""))
            counts[cause] += 1
            key = row["qid"]
            if latest[key] == number or args.all:
                print(f"#{number} {row['day']} {cause} {note} ｜ practice {key}")
        print("全期間", *[f"{key} {n}件" for key, n in counts.most_common()])


def register(group):
    p = command(group, "notes", "誤答の原因と解き直しのメモ", run)
    p.add_argument("number", nargs="?", type=int)
    p.add_argument("cause", nargs="?", choices=CAUSES)
    p.add_argument("--all", action="store_true")
