"""Read-only reports for the local agent."""
from datetime import date, timedelta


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
