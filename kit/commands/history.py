from kit.cli import command
from kit.db import connect
from kit.history import history, independent


def run(args):
    with connect() as db:
        for row in reversed(history(db)[-max(1, args.limit):]):
            result = "自力" if independent(row) else "ヒントあり" if row["ok"] else "要復習"
            print(row["day"], row["qid"], result, f"{row['seconds']}秒", row["mode"])


def register(group):
    command(group, "history", "最近の演習記録", run).add_argument("--limit", type=int, default=15)
