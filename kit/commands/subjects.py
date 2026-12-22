from kit.cli import command
from kit.db import connect
from .targets import targets

SUBJECTS = dict(linear="線形代数", analysis="解析", prob="確率統計", logic="離散・論理",
                trace="プログラミング基礎", algo="アルゴリズム", systems="計算機・OS",
                risk="リスク評価", english="英語", oral="研究・口述", code="実装")


def weights(db, name):
    if name not in {row["name"] for row in targets(db)}:
        raise ValueError("先に target で志望先を登録してください")
    db.execute("""CREATE TABLE IF NOT EXISTS weights(
        school TEXT REFERENCES targets(name), subject TEXT, weight INTEGER,
        PRIMARY KEY(school,subject))""")
    return dict(db.execute("SELECT subject,weight FROM weights WHERE school=?", (name,)))


def replace(db, name, values):
    weights(db, name)
    if not values or any(s not in SUBJECTS or not 1 <= w <= 100 for s, w in values.items()):
        raise ValueError("科目と重み（1〜100）を確認してください")
    db.execute("DELETE FROM weights WHERE school=?", (name,))
    db.executemany("INSERT INTO weights VALUES(?,?,?)", [(name, s, w) for s, w in values.items()])


def run(args):
    with connect() as db:
        if args.values:
            pairs = [x.partition("=") for x in args.values]
            replace(db, args.name, {s: int(w) for s, _, w in pairs})
        for s, w in weights(db, args.name).items():
            print(f"{s} {SUBJECTS[s]} ×{w}")


def register(group):
    p = command(group, "weights", "科目の一覧・配分の全置換 " + " / ".join(SUBJECTS), run)
    p.add_argument("name")
    p.add_argument("values", nargs="*", metavar="科目=重み")
