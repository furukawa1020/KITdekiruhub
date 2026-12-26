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


def review_queue(db, rows, day, items):
    from .metrics import pending
    from .confidence import ratings
    from .select import objective
    prior = [r for r in rows if r["day"] < str(day) and measured(r)]
    done = {r["qid"] for r in rows if r["day"] == str(day) and measured(r)}
    flags = confidence_flags(prior, ratings(db))
    failed = pending(prior, day)
    slow = over_time(prior, items)
    latest = {r["qid"]: r for r in prior}
    selected = {}
    for key, r in latest.items():
        if key in done or key not in items or not objective(items[key]):
            continue
        if not r["ok"] and key in flags:
            rank, reason = 0, flags[key]
        elif key in failed:
            rank, reason = 1, "翌日以降の再確認"
        elif key in flags:
            rank, reason = 2, flags[key]
        elif key in slow:
            rank, reason = 3, "目安時間を超えて正解"
        else:
            continue
        selected[key] = (rank, r["day"], r["id"], reason)
    return {k: v[-1] for k, v in sorted(selected.items(), key=lambda pair: pair[1])}


def transfers(rows, day, items):
    """One new application per skill, after a delayed recovery."""
    from .metrics import recovery
    from .select import objective
    regained = recovery(rows)
    used = {r["qid"] for r in rows}
    latest = {}
    for r in rows:
        if measured(r):
            latest[skill(r["qid"], r["subject"])] = r
    result = {}
    for group, r in latest.items():
        key = r["qid"]
        if key not in items or regained.get(key, (None, None))[1] != str(day):
            continue
        candidates = (q for q in items.values() if q.id not in used and objective(q)
                      and q.subject == r["subject"] and skill(q.id, q.subject) == group)
        q = min(candidates, default=None, key=lambda q: (abs(q.level-items[key].level), q.mins))
        if q:
            result[q.id] = "解き直し後の初見類題"
    return result


def weak_groups(rows):
    from .hub import ENGLISH, CODE
    groups = [(k, win, n) for k, (win, n) in recent(rows).items()
              if k in ENGLISH + CODE and win < n]
    return sorted(groups, key=lambda x: (x[1]/x[2], -x[2], x[0]))[:3]
