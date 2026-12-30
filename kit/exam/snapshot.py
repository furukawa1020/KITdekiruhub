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
