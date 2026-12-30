"""Read-only reports for the local agent."""
from datetime import date, timedelta

from kit.history import history, independent
from . import parse, question
from .plan import attempts
from .pilot import shares


def countdown(db, day):
    from kit.commands.targets import active
    result = []
    for name, exam in active(db):
        if not exam:
            result.append((name, "日程未定"))
        elif exam >= str(day):
            left = (date.fromisoformat(exam) - day).days
            result.append((name, f"{exam}　あと{left}日" if left else "本日"))
    return result


def balance(db, day):
    from collections import Counter
    weights = shares(db, day)
    actual = Counter()
    for row in attempts(history(db), day):
        if row["day"] >= str(day-timedelta(days=6)) and row["subject"] in weights:
            actual[row["subject"]] += max(1, (row["seconds"]+59)//60)
    total = sum(actual.values())
    return sorted(((s, w, actual[s], total*w-actual[s]) for s, w in weights.items()),
                  key=lambda item: (-item[3], item[0]))


def first_attempts(db, day):
    seen = set()
    scores = [[], []]
    for row in attempts(history(db), day):
        q = question(row["qid"])
        if q.prompt in seen:
            continue
        seen.add(q.prompt)
        week = (day-date.fromisoformat(row["day"])).days // 7
        if week < 2:
            scores[week].append(independent(row))
    return [f"{sum(group)}/{len(group)}" if group else "未測定" for group in scores]


def recoveries(db, day):
    from .plan import report
    items = report(history(db), day).values()
    return sum(item.recovered for item in items), sum(item.unresolved for item in items)


def untried(db, day, goal):
    from . import TOPICS
    from .pilot import available, holds
    from .plan import fresh, Pick
    from .timed import views
    rows = attempts(history(db), day)
    seen = rows + [r for r in views(db) if r["day"] <= str(day)]
    excluded = holds(db, day) | {parse(r["qid"])[0] for r in rows}
    limit, weights = available(db, day, goal), shares(db, day)
    if "*" in excluded:
        return []
    picks = []
    for key, topic in TOPICS.items():
        if (key in excluded or topic.subject not in weights or topic.minutes > limit
                or goal.subject and goal.subject != topic.subject):
            continue
        q = fresh(key, seen)
        if q:
            picks.append(Pick(q.id, "未提出のテーマから選択"))
    return picks


def forecast(db, day):
    from kit.commands.budget import minutes
    from kit.commands.review import schedule
    from .pilot import available, Goal, rest
    dates = schedule(attempts(history(db), day))
    output = []
    for i in range(7):
        stamp = day + timedelta(days=i)
        weights = shares(db, stamp)
        items = [question(k) for k, due in dates.items() if max(day, due) == stamp
                 and question(k).subject in weights]
        capacity = minutes(db, stamp) if i else available(db, day, Goal(1440))
        if rest(db, stamp):
            capacity = 0
        output.append((stamp, len(items), sum(q.mins for q in items), capacity))
    return output


def calendar(db, day):
    from datetime import datetime, timezone
    from kit.commands.calendar import fold
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//KIT//Exam Agent//JA"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for due, count, cost, capacity in forecast(db, day):
        if count:
            lines.extend(["BEGIN:VEVENT", f"UID:kit-review-{due}@kit.local", f"DTSTAMP:{stamp}",
                          f"DTSTART;VALUE=DATE:{due:%Y%m%d}",
                          f"DTEND;VALUE=DATE:{due+timedelta(days=1):%Y%m%d}",
                          f"SUMMARY:院試の復習 {count}問（約{cost}分）", "TRANSP:TRANSPARENT",
                          "END:VEVENT"])
    lines.append("END:VCALENDAR")
    return "\r\n".join(map(fold, lines)) + "\r\n"


def today(db, day):
    rows = [r for r in history(db) if r["day"] == str(day) and r["mode"] == "desktop/院試Agent"]
    return (sum(map(independent, rows)), sum(bool(r["ok"] and r["helped"]) for r in rows),
            sum(not r["ok"] for r in rows), sum(r["seconds"] for r in rows))
