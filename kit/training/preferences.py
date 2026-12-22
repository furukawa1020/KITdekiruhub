"""A short joint drill has its own time box, independent of the school plan."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    minutes: int = 15
    percent: int = 60

    def __post_init__(self):
        if not 5 <= self.minutes <= 90 or not 0 <= self.percent <= 100:
            raise ValueError("練習は5〜90分、実装の割合は0〜100％で指定してください。")


def settings(db):
    db.execute("""CREATE TABLE IF NOT EXISTS training_config(
        id INTEGER PRIMARY KEY CHECK(id=1), duration INTEGER, coding INTEGER)""")
    row = db.execute("SELECT duration,coding FROM training_config WHERE id=1").fetchone()
    return Plan(*row) if row else Plan()


def save_plan(db, plan):
    settings(db)
    db.execute("INSERT OR REPLACE INTO training_config VALUES(1,?,?)", (plan.minutes, plan.percent))
