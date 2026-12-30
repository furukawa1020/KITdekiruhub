"""Numbered, reproducible entrance-exam exercises. No evaluation of user input."""
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from random import Random
import re
from typing import Callable

from kit.bank import Question
from kit.grading import correct


@dataclass(frozen=True)
class Step:
    prompt: str
    answer: int | Fraction
    method: str


@dataclass(frozen=True)
class Worked:
    prompt: str
    answer: int | Fraction
    hint: str
    equation: str
    explanation: str
    traps: tuple = ()
    steps: tuple[Step, ...] = ()

    def feedback(self, raw):
        if not raw or correct(raw, (str(self.answer),)):
            return ""
        for value, message in self.traps:
            if correct(raw, (str(value),)):
                return message
        return ""


@dataclass(frozen=True)
class Topic:
    subject: str
    title: str
    minutes: int
    aliases: tuple
    generate: Callable[[Random], Worked]


TOPICS = {}


def topic(key, subject, title, minutes, *aliases):
    def register(generate):
        if key in TOPICS:
            raise ValueError("テーマが重複しています " + key)
        TOPICS[key] = Topic(subject, title, minutes, (title, *aliases), generate)
        return generate
    return register


def parse(qid):
    match = re.fullmatch(r"v-x-([a-z]+)-(0|[1-9][0-9]{0,8})", qid)
    if not match or match[1] not in TOPICS:
        raise ValueError("院試のテーマ名と番号（0〜999999999）を確認してください。")
    return match[1], int(match[2])


@lru_cache(maxsize=512)
def worked(qid):
    key, seed = parse(qid)
    return TOPICS[key].generate(Random(seed))


def question(qid):
    key, _ = parse(qid)
    t = TOPICS[key]
    item = worked(qid)
    return Question(qid, t.subject, 2 if t.minutes <= 3 else 3, t.minutes,
                    item.prompt, (str(item.answer),), item.hint,
                    item.equation + "\n" + item.explanation)


# Registration order also determines the order of the subject browser.
from . import maths, computing, risk
from . import advanced
