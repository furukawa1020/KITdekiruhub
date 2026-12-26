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


def daily(db, day, limit, exclude=(), coding_share=.6):
    from collections import Counter
    from kit.commands.review import schedule
    from .priority import review_queue, transfers
    from .skills import name
    rows = [r for r in history(db) if r["day"] <= str(day)]
    items = bank()
    missed = review_queue(db, rows, day, items)
    missed.update(transfers(rows, day, items))
    order = {k: i for i, k in enumerate(missed)}
    dates = schedule(rows)
    used = Counter()
    counts = Counter()
    for r in rows:
        counts[skill(r["qid"], r["subject"])] += 1
        if r["day"] == str(day):
            used[r["subject"]] += max(1, (r["seconds"] + 59)//60)
    candidates = [q for q in items.values() if objective(q) and q.id not in exclude
                  and (q.id in missed or dates.get(q.id, day) <= day)]
    shares = {"code": coding_share, "english": 1-coding_share}
    result = []
    while limit > 0:
        fits = [q for q in candidates if q.mins <= limit and shares[q.subject] > 0]
        if not fits:
            break

        def rank(q):
            group = skill(q.id, q.subject)
            return (order.get(q.id, len(order)), (used[q.subject]+1)/shares[q.subject],
                    q.id not in dates, counts[group], q.level, q.mins)

        q = min(fits, key=rank)
        reason = missed[q.id] if q.id in missed else "復習" if q.id in dates else "初見"
        result.append((q, f"{name(skill(q.id, q.subject))}・{reason}"))
        candidates.remove(q)
        limit -= q.mins
        used[q.subject] += q.mins
        counts[skill(q.id, q.subject)] += 1
    return result
