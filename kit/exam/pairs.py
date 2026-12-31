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


def records(db, day):
    db.execute("""CREATE TABLE IF NOT EXISTS pair_log(
        id INTEGER PRIMARY KEY, day TEXT NOT NULL, topic TEXT NOT NULL, seed INTEGER NOT NULL,
        first INTEGER NOT NULL, second INTEGER NOT NULL, seconds INTEGER NOT NULL)""")
    return db.execute("SELECT * FROM pair_log WHERE day<=? ORDER BY day,id", (str(day),)).fetchall()


def save(db, day, key, seed, scores, elapsed):
    from math import ceil
    records(db, day)
    if key not in TOPICS or len(scores) != 2 or not all(type(v) is bool for v in scores):
        raise ValueError("出題と採点の結果を確認してください。")
    ident = db.execute("INSERT INTO pair_log VALUES(NULL,?,?,?,?,?,?)",
                       (str(day), key, seed, *scores, max(0, ceil(elapsed)))).lastrowid
    from kit.history import history
    history(db)
    db.execute("CREATE TABLE IF NOT EXISTS pair_anchor(id INTEGER PRIMARY KEY, attempt INTEGER)")
    db.execute("INSERT OR REPLACE INTO pair_anchor SELECT ?, COALESCE(MAX(id),0) FROM attempts",
               (ident,))


def latest(rows):
    # One scheduling decision per topic per day. A same-day correction
    # should not silently cancel tomorrow's retrieval practice.
    result = {}
    for row in rows:
        previous = result.get(row["topic"])
        if previous is None or previous["day"] != row["day"]:
            result[row["topic"]] = row
    return result


def due(row):
    return date.fromisoformat(row["day"]) + timedelta(days=4 if row["first"] and row["second"] else 1)


def next_seed(key, rows, day, *, opened=(), last=None):
    row = (latest(rows) if last is None else last).get(key)
    if not row:
        return 0
    if due(row) > day:
        return None
    if row["first"] and row["second"]:
        return fresh(key, [*rows, *opened])
    return row["seed"]


def fresh(key, rows):
    used = {row["seed"] for row in rows if row["topic"] == key}
    seen = {exercise(key, seed) for seed in used}
    for seed in range(len(used)+128):
        if seed not in used and exercise(key, seed) not in seen:
            return seed
    return None


def changed(rows):
    last = {r["topic"]: r for r in rows if r["topic"] in TOPICS}
    return {key: r["seed"] for key, r in last.items() if r["first"] and not r["second"]}


@dataclass(frozen=True)
class Task:
    key: str
    seed: int
    mins = 3
    level = 2

    @property
    def id(self):
        return f"duo-{self.key}-{self.seed}"

    @property
    def subject(self):
        return TOPICS[self.key].subject


def seen(db):
    db.execute("""CREATE TABLE IF NOT EXISTS pair_seen(topic TEXT, seed INTEGER,
               PRIMARY KEY(topic,seed))""")
    return db.execute("SELECT * FROM pair_seen").fetchall()


def open_case(db, key, seed):
    seen(db)
    db.execute("INSERT OR IGNORE INTO pair_seen VALUES(?,?)", (key, seed))


def suggest(db, day, plan, rows, limit):
    from .cross import Option
    from .pilot import holds
    if limit < Task.mins:
        return
    excluded = holds(db, day)
    last = latest(rows)
    opened = seen(db)
    for key, topic in TOPICS.items():
        if topic.group in excluded:
            continue
        prior = last.get(key)
        if not prior and plan.mode == "review":
            continue
        seed = next_seed(key, rows, day, opened=opened, last=last)
        if seed is None:
            continue
        if plan.mode == "new":
            seed = fresh(key, rows+opened)
            if seed is None:
                continue
            prior = None
        if prior:
            failed = not prior["first"] or not prior["second"]
            reason = "同じ条件で解き直す" if failed else "別の数値で定着を確認"
            yield Option(Task(key, seed), "二段階演習　"+reason, 1 if failed else 2)
        else:
            yield Option(Task(key, seed), "二段階演習　条件を変えて比較", 4)


def first_pass(rows):
    seen_tasks = set()
    stats = {}
    for row in rows:
        key = row["topic"]
        if key not in TOPICS:
            continue
        task = key, exercise(key, row["seed"])
        if task in seen_tasks:
            continue
        seen_tasks.add(task)
        result = stats.setdefault(TOPICS[key].subject, [0, 0, 0])
        result[0] += 1
        result[1] += int(row["first"] and row["second"])
        result[2] += int(row["first"] and not row["second"])
    return stats

from . import pair_code

from . import pair_english

from . import pair_theory
