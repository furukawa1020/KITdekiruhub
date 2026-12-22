from datetime import date
from time import monotonic

from kit.cli import command
from kit.db import connect
from kit.history import history
from .budget import minutes
from .practice import ask
from .today import plan, options, time_limit


def session(db, limit=None, focus=None):
    today = date.today()
    if limit is None:
        spent = sum(max(1, (r["seconds"] + 59) // 60) for r in history(db)
                    if r["day"] == today.isoformat())
        limit = max(0, minutes(db, today) - spent)
    start = monotonic()
    tried = set()
    total = passed = estimated = 0
    while (remaining := limit - max(estimated, int((monotonic() - start) / 60))) > 0:
        choices = plan(db, today, remaining, tried, focus)
        if not choices:
            print("今日の候補はここまで。")
            break
        q, reason = choices[0]
        print(f"残り約{remaining}分 ｜ {reason}")
        tried.add(q.id)
        result = ask(db, q, "coach")
        if result == ":q":
            break
        if result == ":s":
            continue
        estimated += q.mins
        total += 1
        passed += result == "pass"
    print(f"今回の自力正解 {passed}/{total}問 ｜ review --all で復習予定を確認")


def run(args):
    with connect() as db:
        session(db, time_limit(args), args.focus)


def register(group):
    options(command(group, "coach", "正誤に応じて次の問題を選ぶ", run))
