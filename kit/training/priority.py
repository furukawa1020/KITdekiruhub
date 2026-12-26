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
