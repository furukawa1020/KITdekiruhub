from kit.bank import lookup
from kit.cli import command
from kit.db import connect
from .practice import ask
from .research import draft

FIELDS = ("fit", "why", "gap", "question", "metric", "method", "ethics", "timeline",
          "method", "ethics", "metric", "method", "metric", "gap")


def run(args):
    order = [5, 6, 9, 10, 11, 12, 13, 14] if args.risk else [2, 1, 3, 4, 8, 7, 5, 6]
    with connect() as db:
        notes = draft(db, args.name)
        for index in order[:args.count]:
            field = FIELDS[index-1]
            if field in notes:
                print("今回の論点", notes[field])
            q = lookup(f"oral{index}")
            result = ask(db, q, "oral")
            if result == ":q":
                break
            if result == ":s":
                continue
            prompt = q.why.split("。")[-1] if result == "pass" else "具体例を一つに絞って言い直してください。"
            print("追加質問 ｜", prompt)
            if input("声に出してからEnter（:q 終了）> ") == ":q":
                break


def register(group):
    p = command(group, "oral", "研究計画の模擬面接と追加質問", run)
    p.add_argument("--name", default="default")
    p.add_argument("--count", type=int, choices=range(1, 9), default=3)
    p.add_argument("--risk", action="store_true", help="リスク・回復力から始める")
