from pathlib import Path
from time import time
from uuid import uuid4

from kit.bank import lookup
from kit.cli import command
from kit.db import connect, home
from kit.history import record
from .codebook import CASES, statement
from .judge import judge


def run(args):
    q = lookup(args.id)
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS challenges(
            qid TEXT PRIMARY KEY, path TEXT, start REAL, seconds INTEGER)""")
        row = db.execute("SELECT * FROM challenges WHERE qid=?", (q.id,)).fetchone()
        if args.submit:
            if not row:
                raise ValueError("先に challenge で開始してください")
            elapsed = max(0, time() - row["start"])
            path = home() / "solutions" / row["path"]
            if Path(row["path"]).name != row["path"] or path.is_symlink():
                raise ValueError("解答ファイルを確認してください")
            ok = judge(q.id, path)
            late = elapsed > row["seconds"]
            print(f"{elapsed:.0f}秒 / {row['seconds']}秒", "時間超過" if late else "制限内")
            db.execute("DELETE FROM challenges WHERE qid=?", (q.id,))
            record(db, q, ok and not late, args.hint, elapsed, "challenge")
            if not ok or late:
                print(q.hint, q.why)
                return 1
            return
        statement(q.id)
        if not row:
            mins = args.minutes if args.minutes is not None else q.mins
            if not 1 <= mins <= 180:
                raise ValueError("1〜180分を指定してください")
            folder = home() / "solutions"
            folder.mkdir(exist_ok=True, mode=0o700)
            name = f"{q.id}-{uuid4().hex[:12]}.py"
            with (folder / name).open("x", encoding="utf-8") as f:
                f.write("# 標準入力を読み、答えだけを標準出力へ\n")
            db.execute("INSERT INTO challenges VALUES(?,?,?,?)", (q.id, name, time(), mins*60))
            row = db.execute("SELECT * FROM challenges WHERE qid=?", (q.id,)).fetchone()
        print("解答先", home() / "solutions" / row["path"])
        print(f"残り {max(0, row['seconds'] - int(time() - row['start']))}秒")
        print(f"自作解答のみ提出  python -m kit challenge {q.id} --submit")


def register(group):
    p = command(group, "challenge", "実装テスト開始・残り時間・自作解答の実行（隔離なし）", run)
    p.add_argument("id", choices=CASES)
    p.add_argument("--minutes", type=int)
    p.add_argument("--submit", action="store_true")
    p.add_argument("--hint", action="store_true")
