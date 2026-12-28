"""Additional worked problems. All answers use exact arithmetic."""
from fractions import Fraction as F
from math import comb, factorial

from . import Worked, topic


@topic("singular", "linear", "行列式が0になる条件", 3, "特異行列")
def singular(r):
    a, b, c = r.sample(range(2, 12), 3)
    x = F(b*c, a)
    return Worked(
        f"行列 [[{a},{b}],[{c},x]] が逆行列を持たないときの x は？",
        x, "逆行列がないとき、二つの行は比例します。",
        f"行列式は {a}x−{b}×{c}。これが0になるようにします。",
        f"対角方向の積を等しくすると {a}x={b*c} から x={x}。",
        ((b*c, "右上と左下を掛けた後、左上の係数でも割ります。"),
         (F(a*b, c), "左上と右下を掛け合わせた積が、もう一方の対角の積に等しくなります。")))
