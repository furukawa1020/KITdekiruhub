"""Two-part problems for theory practice."""
from fractions import Fraction
from . import Step
from .pairs import Pair, topic


@topic("rank", "linear", "singular", "線形代数・階数　行の従属を崩したときの階数")
def make_rank(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"行列の第1行が [{a}, {b}]、第2行が [{a*c}, {b*c}] である。",
        Step("行列の階数は？", 1,
             f"第2行は第1行の {c} 倍。非ゼロの行が1本残る。"),
        Step("右下の成分だけを1増やすと階数は？", 2,
             f"行列式は {a}×{b*c+1}−{b}×{a*c} = {a}。0でないので独立。"),
    )
