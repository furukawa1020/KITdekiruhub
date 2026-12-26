"""Two complete, adjacent seven-day windows, ending today."""
from dataclasses import dataclass
from datetime import timedelta

from kit.history import independent
from .metrics import measured


@dataclass
class Window:
    days: int = 0
    seconds: int = 0
    total: int = 0
    first: int = 0
    solved: int = 0


def compare(rows, day):
    result = [{key: Window() for key in ("code", "english")} for _ in range(2)]
    active = set()
    seen = set()
    last = str(day)
    split = str(day-timedelta(days=6))
    start = str(day-timedelta(days=13))
    for r in rows:
        qid, stamp = r["qid"], r["day"]
        first = qid not in seen
        seen.add(qid)
        if not start <= stamp <= last or not measured(r):
            continue
        index = int(stamp < split)
        bucket = result[index][r["subject"]]
        key = (r["subject"], stamp)
        bucket.days += key not in active
        active.add(key)
        bucket.total += 1
        if r["mode"] != "judge":
            bucket.seconds += r["seconds"]
        if first:
            bucket.first += 1
            bucket.solved += independent(r)
    return result
