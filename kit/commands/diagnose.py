from datetime import date

from kit.bank import bank
from kit.cli import command
from kit.db import connect
from kit.history import history
from kit.priority import priority
from .mastery import stats
from .practice import ask
from .subjects import SUBJECTS


def run(args):
    with connect() as db:
        weights = priority(db, date.today())
        rows = history(db)
        counts = stats(rows)
        seen = {r["qid"] for r in rows}
        pool = list(bank().values())
        order = sorted(weights, key=lambda s: (counts[s][1], -weights[s]))
        weak = []
        for s in order[:args.count]:
            q = min((q for q in pool if q.subject == s),
                    key=lambda q: (q.id in seen, abs(q.level-1), q.mins, q.id))
            print("診断 ｜", SUBJECTS[s])
            result = ask(db, q, "diagnose")
            if result == ":q":
                break
            if result == "review":
                weak.append(SUBJECTS[s])
        if weak:
            print("次の復習候補", "・".join(weak))
        print("today で現在の計画を確認できます。")


def register(group):
    p = command(group, "diagnose", "未着手の分野から基礎を確認", run)
    p.add_argument("--count", type=int, default=5, choices=range(1, len(SUBJECTS)+1))
