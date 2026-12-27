"""One previously unseen problem, with no hints or technique labels."""
from collections import Counter
from datetime import date

from kit.bank import bank
from kit.history import history
from .exposure import displays
from .listening import transcript
from .select import objective
from .skills import skill
from .proof import observations


def pick(db, subject, minutes=15, day=None, group=None):
    today = str(day or date.today())
    used = set(displays(db)) | {r["qid"] for r in history(db)}
    missed, counts = {}, Counter()
    for stamp, q, status in observations(db):
        if q.subject != subject or stamp > today:
            continue
        key = skill(q.id, subject)
        counts[key] += 1
        if status == "通過":
            missed.pop(key, None)
        elif stamp < today and status not in ("時間不明", "初回未提出"):
            missed[key] = q.level
    available = (q for q in bank().values() if q.subject == subject and q.id not in used
                 and q.mins <= minutes and objective(q) and not transcript(q)
                 and (not group or skill(q.id, subject) == group))

    def rank(q):
        key = skill(q.id, subject)
        return key not in missed, abs(q.level-missed.get(key, 1)), counts[key], q.mins, q.id

    return min(available, key=rank, default=None)
