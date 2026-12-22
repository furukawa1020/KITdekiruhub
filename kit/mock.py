from kit.bank import bank
from kit.history import history


def select(db, subjects):
    latest = {row["qid"]: row["id"] for row in history(db)}
    questions = list(bank().values())
    return [min((q for q in questions if q.subject == subject and q.answers[0] != "@self"),
                key=lambda q: (latest.get(q.id, 0), abs(q.level - 2), q.id))
            for subject in subjects]


def clock(name, elapsed, seconds):
    print(f"{name} {int(elapsed)}秒 / {seconds}秒", "超過" if elapsed > seconds else "制限内")
