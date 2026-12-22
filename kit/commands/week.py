from collections import Counter
from datetime import date, timedelta

from kit.cli import command
from kit.db import connect
from .budget import DAYS, minutes
from .deadlines import due
from .subjects import SUBJECTS
from .targets import targets
from .today import plan


def run(args):
    with connect() as db:
        start = date.today()
        exclude = set()
        events = [(row["day"], row["title"]) for row in due(db)]
        events += [(row["exam"], row["name"]+" 試験") for row in targets(db)]
        for offset in range(7):
            day = start + timedelta(days=offset)
            items = plan(db, day, exclude=exclude)
            times = Counter()
            for q, _ in items:
                times[SUBJECTS[q.subject]] += q.mins
                exclude.add(q.id)
            label = "休養日" if not minutes(db, day) else f"{times.total()}/{minutes(db, day)}分"
            print(day, DAYS[day.weekday()], label, *[f"{s}{n}分" for s, n in times.items()])
            for deadline, event in events:
                if deadline == str(day):
                    print("  予定 ｜", event)
        print("現在の履歴に基づく仮予定です。解答結果に応じて毎日更新されます。")


def register(group):
    command(group, "week", "今日から7日間の予定と学習配分", run)
