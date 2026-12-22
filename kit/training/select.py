"""Build short, skill-aware sessions using the existing question bank."""
from kit.bank import bank
from kit.history import history, independent
from .skills import skill


def sibling(q, rows, limit, exclude=()):
    used = {row["qid"] for row in rows} | set(exclude) | {q.id}
    group = skill(q.id, q.subject)
    candidates = [item for item in bank().values()
                  if item.id not in used and item.subject == q.subject
                  and skill(item.id, item.subject) == group and item.mins <= limit]
    return min(candidates, key=lambda item: (abs(item.level-q.level), item.mins), default=None)


def transfer_results(rows):
    from .metrics import measured
    seen, failed, results = set(), set(), {}
    for row in rows:
        key = row["qid"]
        group = skill(key, row["subject"])
        if measured(row):
            if group in failed and key not in seen:
                results[key] = independent(row)
            if not independent(row):
                failed.add(group)
        seen.add(key)
    return results
