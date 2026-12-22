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


def objective(q):
    from kit.commands.codebook import CASES
    return q.id in CASES or (q.subject == "english" and q.answers[0] != "@self")


def diagnosis(rows, limit, exclude=()):
    """Balance a programming task with different language skills, unseen first."""
    from collections import Counter
    groups = Counter(skill(r["qid"], r["subject"]) for r in rows)
    seen = {r["qid"] for r in rows} | set(exclude)
    pool = [q for q in bank().values() if objective(q) and q.id not in seen]
    picked = []
    for subject in ("code", "english", "english", "english"):
        candidates = [q for q in pool if q.subject == subject and q.mins <= limit
                      and skill(q.id, q.subject) not in {skill(x.id, x.subject) for x in picked}]
        if candidates:
            q = min(candidates, key=lambda x: (groups[skill(x.id, x.subject)], x.level, x.mins))
            limit -= q.mins
            picked.append(q)
    return picked
