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
