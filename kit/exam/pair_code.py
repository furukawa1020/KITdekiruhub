"""Two-part problems for code practice."""
from . import Step
from .pairs import Pair, topic


@topic("checksum", "code", "prefix", "累積和　半開区間と右端を含む区間の和")
def make_checksum(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    values = [a, b, c, a+c, b+c]
    sums = [0]
    for value in values:
        sums.append(sums[-1] + value)
    return Pair(
        f"0始まりの配列 {values}。P[k] は先頭 k 個の和。",
        Step("添字 [1, 3) の和は？", sums[3]-sums[1],
             f"P[3]−P[1] = {sums[3]}−{sums[1]}。添字3は含めない。"),
        Step("右端も含む [1, 3] の和は？", sums[4]-sums[1],
             f"添字3を含めるには、先頭4個を取る。P[4]−P[1] = {sums[4]}−{sums[1]}。"),
    )
