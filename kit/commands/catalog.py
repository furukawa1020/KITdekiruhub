from kit.bank import bank
from kit.cli import command
from .subjects import SUBJECTS


def run(args):
    for q in bank().values():
        if args.subject and q.subject != args.subject or args.level and q.level != args.level:
            continue
        if args.find.casefold() in (q.id + " " + q.prompt).casefold():
            print(f"{q.id:12} {SUBJECTS[q.subject]} Lv{q.level} {q.mins}分  {q.prompt.splitlines()[0]}")


def register(group):
    p = command(group, "list", "問題の一覧と検索", run)
    p.add_argument("subject", nargs="?", choices=SUBJECTS)
    p.add_argument("--level", type=int, choices=[1, 2, 3])
    p.add_argument("--find", default="")
