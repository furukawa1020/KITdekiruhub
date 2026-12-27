"""Measure observed performance, keeping self-assessments separate."""
from collections import defaultdict
from dataclasses import dataclass

from kit.history import independent
from .skills import skill


@dataclass
class Score:
    fresh: int = 0
    unaided: int = 0
    repeats: int = 0
    self_rated: int = 0
    assisted: int = 0


def measured(row):
    return "自己評価" not in row["mode"] and (
        row["subject"] == "english" or
        row["subject"] == "code" and row["mode"] in
        {"judge", "challenge", "desktop/judge", "exam/code", "blind/code", "desktop/failed"}
    )


def breakdown(rows):
    seen = set()
    result = defaultdict(Score)
    for r in rows:
        if r["subject"] not in ("english", "code"):
            continue
        score = result[skill(r["qid"], r["subject"])]
        first = r["qid"] not in seen
        seen.add(r["qid"])
        if not measured(r):
            score.self_rated += 1
            continue
        score.assisted += bool(r["helped"])
        if first:
            score.fresh += 1
            score.unaided += independent(r)
        else:
            score.repeats += 1
    return dict(result)


def recovery(rows):
    """Map unique items to (latest difficulty date, later unaided pass or None)."""
    state = {}
    for r in rows:
        if not measured(r):
            continue
        key, day = r["qid"], r["day"]
        if not independent(r):
            state[key] = (day, None)
        elif key in state:
            missed, recovered = state[key]
            if not recovered and day > missed:
                state[key] = (missed, day)
    return state


def pending(rows, day):
    return {k for k, (miss, passed) in recovery(rows).items() if not passed and miss < str(day)}


def pace(rows):
    """Only include actual solving time. CLI judge times are process runtimes."""
    from statistics import median
    from kit.bank import bank
    pool = bank()
    timed = defaultdict(list)
    for row in rows:
        q = pool.get(row["qid"])
        if (not q or not row["seconds"] or not measured(row)
                or row["mode"] in ("judge", "challenge")):
            continue
        limit = 900 if row["mode"] == "exam/code" else q.mins*60
        timed[q.subject].append((row["seconds"], independent(row) and row["seconds"] <= limit))
    return {key: (median(s for s, _ in samples), sum(ok for _, ok in samples), len(samples))
            for key, samples in timed.items()}
