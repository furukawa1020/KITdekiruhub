"""Decide the next entrance-exam action from the local attempt log."""
from collections import defaultdict
from datetime import date
from dataclasses import dataclass

from kit.commands.review import schedule
from kit.history import history, independent
from . import TOPICS, parse, question
from .plan import Pick, attempts


@dataclass(frozen=True)
class Goal:
    minutes: int = 10


def available(db, day, goal):
    from kit.agent import overview
    return min(overview(db, day)["left"], goal.minutes)


def shares(db, day):
    from kit.commands.targets import active, targets
    from kit.priority import priority
    if targets(db) and not active(db):
        return {}
    weights = priority(db, day)
    subjects = {t.subject for t in TOPICS.values()}
    total = sum(v for k, v in weights.items() if k in subjects)
    return {k: v/total for k, v in weights.items() if k in subjects and v}


def reviews(rows, day):
    groups = defaultdict(list)
    for row in rows:
        groups[row["qid"]].append(row)
    result = defaultdict(list)
    for qid, due in schedule(rows).items():
        if due > day:
            continue
        group = groups[qid]
        last = group[-1]
        reason = "定期復習" if independent(last) else "支援あり" if last["ok"] else "前回の誤答"
        rank = 2 if independent(last) else 1
        result[parse(qid)[0]].append(((rank, due, qid), Pick(qid, f"{reason}　復習日 {due}")))
    return result


def plan(db, day, goal=Goal()):
    rows = attempts(history(db), day)
    limit = available(db, day, goal)
    weights = shares(db, day)
    due = reviews(rows, day)
    seen = {r["qid"] for r in rows}
    choices = []
    for key, topic in TOPICS.items():
        if topic.minutes > limit or topic.subject not in weights:
            continue
        if due[key]:
            choices.append(min(due[key]))
            continue
        q = question(f"v-x-{key}-0")
        if q.id in seen:
            continue
        weight = weights[topic.subject]
        item = Pick(q.id, f"未着手のテーマ　数値演習の配分 {weight:.0%}")
        choices.append(((5, date.max, -weight, topic.minutes), item))
    choices.sort(key=lambda pair: pair[0])
    return [item for _, item in choices[:1]]
