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


def run(key, source, seed=None):
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from kit.commands.judge import check
    seed, cases = extra(key, seed)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "extra.py"
        path.write_text(source, encoding="utf-8")
        for n, (data, expected) in enumerate(cases, 1):
            error = check(path, data, expected)
            if error:
                return (f"追試 {n} / {len(cases)} 件目で停止（番号 {seed}）\n"
                        f"入力\n{data}\n期待する出力\n{expected}\n{error}", (data, expected))
    return f"追加 {len(cases)} 件を通過（番号 {seed}）。本提出は別に行ってください。", None
