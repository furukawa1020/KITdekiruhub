from secrets import randbelow

from kit.cli import command
from kit.db import connect
from kit.variations import variant
from .practice import ask


def run(args):
    seed = randbelow(10**9) if args.seed is None else args.seed
    q = variant(f"v-{args.subject}-{seed}")
    with connect() as db:
        ask(db, q, "vary")


def register(group):
    p = command(group, "vary", "数字を変えて数学の同型問題を練習", run)
    p.add_argument("subject", choices=["linear", "analysis", "prob"])
    p.add_argument("--seed", type=int)
