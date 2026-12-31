"""Two related decisions, scored separately. Reproduce each case from its seed."""
from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction
from random import Random
from typing import Callable

from kit.grading import correct, number, normalize
from . import Step


@dataclass(frozen=True)
class Pair:
    context: str
    first: Step
    second: Step

    def grade(self, left, right):
        if any(number(normalize(s)) is None for s in (left, right)):
            raise ValueError("両方に数値を入力してください。分数は 1/3 の形で書けます。")
        return (correct(left, (str(self.first.answer),)),
                correct(right, (str(self.second.answer),)))


@dataclass(frozen=True)
class Topic:
    subject: str
    group: str
    title: str
    make: Callable[[Random], Pair]


TOPICS = {}


def topic(key, subject, group, title):
    def register(make):
        if key in TOPICS:
            raise ValueError(key)
        TOPICS[key] = Topic(subject, group, title, make)
        return make
    return register


def exercise(key, seed):
    return TOPICS[key].make(Random(seed))


@topic("pooled", "prob", "unbiased", "集団の合併と平均の修正")
def pooled(r):
    n, m = r.randint(3, 10), r.randint(11, 20)
    x, y = r.randint(40, 60), r.randint(65, 90)
    total = n*x + m*y
    return Pair(f"A群{n}人の平均は{x}点、B群{m}人の平均は{y}点です。",
                Step("全員の合計点は？", total, f"人数を掛けて足す。{n}×{x} + {m}×{y}"),
                Step("1人の点数に集計漏れが5点あった。補正後の全体平均は？",
                     Fraction(total+5, n+m), f"人数は変わらないので ({total}+5)/{n+m}。"))
