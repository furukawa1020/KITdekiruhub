"""Review signals for the two automatically scored subjects."""
from collections import defaultdict, deque

from kit.history import independent
from .metrics import measured
from .skills import skill


def recent(rows):
    groups = defaultdict(lambda: deque(maxlen=5))
    for r in rows:
        if measured(r):
            groups[skill(r["qid"], r["subject"])].append(independent(r))
    return {key: (sum(values), len(values)) for key, values in groups.items()}


def confidence_flags(rows, ratings):
    flags = {}
    for r in rows:
        if not measured(r):
            continue
        key = r["qid"]
        value = ratings.get(r["id"])
        flags.pop(key, None)
        if value == "自信あり" and not r["ok"]:
            flags[key] = "自信のあった誤答"
        elif value == "勘" and independent(r):
            flags[key] = "勘で正解"
    return flags


def over_time(rows, items):
    slow = set()
    for r in rows:
        key = r["qid"]
        if key not in items or not measured(r) or r["mode"] in ("judge", "challenge"):
            continue
        slow.discard(key)
        limit = 900 if r["mode"] == "exam/code" else items[key].mins*60
        if independent(r) and r["seconds"] > limit:
            slow.add(key)
    return slow
