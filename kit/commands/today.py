from collections import Counter
from datetime import date, timedelta

from kit.bank import bank
from kit.variations import add_seen
from kit.cli import command
from kit.db import connect
from kit.history import history, independent
from kit.priority import priority
from .budget import minutes
from .mastery import stats
from .review import schedule
from .subjects import SUBJECTS


def plan(db, day, limit=None, exclude=(), focus=None, *, account=True):
    rows = [r for r in history(db) if r["day"] <= day.isoformat()]
    dates = schedule(rows)
    latest = {r["qid"]: r for r in rows}
    weights = priority(db, day) if not focus else {focus: 1}
    strengths = stats(rows)
    used = Counter()
    if account:
        for r in rows:
            if r["day"] == day.isoformat():
                used[r["subject"]] += max(1, (r["seconds"] + 59) // 60)
    left = minutes(db, day) - used.total() if limit is None else limit
    # Keep high-weight subjects from filling every short session.
    # Recent minutes have a smaller influence than today's work.
    recent = Counter()
    cutoff = (day - timedelta(days=6)).isoformat()
    for r in rows:
        if cutoff <= r["day"] < day.isoformat():
            recent[r["subject"]] += max(1, (r["seconds"] + 59) // 60)
    options = []
    for q in add_seen(bank(), rows).values():
        s = q.subject
        if s not in weights or q.id in exclude or dates.get(q.id, day) > day:
            continue
        passed, seen = strengths[s]
        level = 1 + int(passed >= 2) + int(passed >= 4 and passed / max(1, seen) >= .7)
        score = weights[s] * (2 - (passed + 1) / (seen + 2))
        reason = "未着手" if not seen else "新しい問題"
        if q.id in dates:
            late = (day - dates[q.id]).days
            weak = not independent(latest[q.id])
            score *= (5 if weak else 2) + min(7, late)
            reason = "前回は要復習" if weak else "復習日"
        else:
            score /= 1 + abs(q.level - level)
        options.append((q, score, f"{reason}・配分{weights[s]:.0%}"))
    result = []
    while left > 0:
        fits = [item for item in options if item[0].mins <= left]
        if not fits:
            break
        def rank(option):
            q, score, _ = option
            load = used[q.subject] + .25 * recent[q.subject]
            return score / (1 + load)

        item = max(fits, key=rank)
        options.remove(item)
        q, _, reason = item
        used[q.subject] += q.mins
        left -= q.mins
        result.append((q, reason))
    return result


def show(items):
    if not items:
        print("今の枠で新たに取り組む問題はありません。休憩するか、list から選べます。")
        return
    for q, reason in items:
        print(f"{q.id:<12} {q.mins}分  {SUBJECTS[q.subject]}  {reason}")
    print(f"計{sum(q.mins for q, _ in items)}分 ｜ coach で始める")


def run(args):
    with connect() as db:
        show(plan(db, date.today(), time_limit(args), focus=args.focus))


def options(parser):
    duration = parser.add_mutually_exclusive_group()
    duration.add_argument("--minutes", type=int, help="今回の時間枠（分）")
    duration.add_argument("--quick", action="store_true", help="5分だけ")
    parser.add_argument("--focus", choices=SUBJECTS, help="今回に限りこの科目に集中")


def time_limit(args):
    if args.quick:
        return 5
    if args.minutes is not None and not 0 <= args.minutes <= 1440:
        raise ValueError("0〜1440分で指定してください")
    return args.minutes


def register(group):
    options(command(group, "today", "今日の問題と選んだ理由", run))
