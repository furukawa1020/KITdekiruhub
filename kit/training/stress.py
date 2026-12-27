"""Fresh small inputs for a second check of the learner's own code."""
from random import randrange

from kit.commands.codebook import CASES
from .oracle import expand


def extra(key, seed=None, count=5):
    if not 1 <= count <= 20:
        raise ValueError("追加件数は1〜20件です。")
    if seed is None:
        seed = randrange(1_000_000_000)
    baseline = CASES[key]
    batch = expand({key: baseline}, seed, count)[key][len(baseline):]
    if len(batch) != count:
        raise ValueError("追加ケースを作れませんでした。")
    return seed, batch
