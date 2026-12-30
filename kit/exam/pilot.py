"""Decide the next entrance-exam action from the local attempt log."""
from dataclasses import dataclass

from kit.history import history
from . import TOPICS, question
from .plan import Pick, attempts


@dataclass(frozen=True)
class Goal:
    minutes: int = 10


def available(db, day, goal):
    from kit.agent import overview
    return min(overview(db, day)["left"], goal.minutes)


def plan(db, day, goal=Goal()):
    rows = attempts(history(db), day)
    limit = available(db, day, goal)
    seen = {r["qid"] for r in rows}
    choices = []
    for key, topic in TOPICS.items():
        if topic.minutes > limit:
            continue
        q = question(f"v-x-{key}-0")
        if q.id in seen:
            continue
        item = Pick(q.id, "未着手のテーマ")
        choices.append((topic.minutes, item))
    choices.sort(key=lambda pair: pair[0])
    return [item for _, item in choices[:1]]
