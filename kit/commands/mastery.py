from collections import Counter

from kit.bank import bank
from kit.cli import command
from kit.db import connect
from kit.history import history, independent
from .subjects import SUBJECTS


def stats(rows):
    latest = {r["qid"]: r for r in rows}
    passed = Counter(r["subject"] for r in latest.values() if independent(r))
    seen = Counter(r["subject"] for r in latest.values())
    return {s: (passed[s], seen[s]) for s in SUBJECTS}


def run(args):
    with connect() as db:
        result = stats(history(db))
    totals = Counter(q.subject for q in bank().values())
    for s, (passed, seen) in result.items():
        rate = f"{passed/seen:.0%}" if seen else "未着手"
        print(f"{SUBJECTS[s]}  自力 {rate}  {passed}/{seen}問  教材{totals[s]}問")


def register(group):
    command(group, "mastery", "問題ごとの直近の自力正解率（自己評価含む）", run)
