from datetime import date, timedelta

from kit.bank import bank
from kit.variations import add_seen
from kit.cli import command
from kit.db import connect
from kit.history import history, independent
from .practice import ask


def schedule(rows):
    streak, due, last_day = {}, {}, {}
    intervals = (1, 2, 5, 10, 21, 42)
    for row in rows:
        key = row["qid"]
        if not independent(row):
            streak[key] = 0
        elif last_day.get(key) != row["day"]:
            streak[key] = min(len(intervals)-1, streak.get(key, 0)+1)
        last_day[key] = row["day"]
        due[key] = date.fromisoformat(row["day"]) + timedelta(days=intervals[streak[key]])
    return due


def run(args):
    questions = bank()
    with connect() as db:
        dates = schedule(history(db))
        add_seen(questions, history(db))
        found = False
        for key, day in sorted(dates.items(), key=lambda item: item[1]):
            if day <= date.today() or args.all:
                print(day, key)
                found = True
                if args.start and key in questions and ask(db, questions[key], "review") == ":q":
                    break
        if not found:
            print("今日までの復習はありません。")


def register(group):
    p = command(group, "review", "復習期限を確認し、解き直す", run)
    p.add_argument("--all", action="store_true")
    p.add_argument("--start", action="store_true")
