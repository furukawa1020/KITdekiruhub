from collections import Counter
from datetime import date

from kit.commands.subjects import SUBJECTS, weights
from kit.commands.targets import targets


def priority(db, today):
    totals = Counter()
    schools = targets(db)
    for name, exam in schools:
        left = (date.fromisoformat(exam) - today).days if exam else None
        if left is not None and left < 0:
            continue
        urgency = 1 if left is None else 1 + 60 / (30 + left)
        shares = weights(db, name) or dict.fromkeys(SUBJECTS, 1)
        total = sum(shares.values())
        for s, weight in shares.items():
            totals[s] += urgency * weight / total
    if not schools:
        return dict.fromkeys(SUBJECTS, 1 / len(SUBJECTS))
    return {s: t / totals.total() for s, t in totals.items()}
