from time import monotonic

from kit.cli import command
from kit.db import connect
from kit.grading import correct
from kit.history import record
from kit.mock import clock, select
from .subjects import SUBJECTS


def run(args):
    if not 1 <= args.minutes <= 240:
        raise ValueError("1〜240分の範囲で指定してください")
    with connect() as db:
        items = select(db, ["linear", "analysis", "prob"])
        print(f"数学ミニ演習 ｜ {args.minutes}分。空欄は誤答。:q で記録せず終了")
        start = last = monotonic()
        attempts = []
        for q in items:
            print(SUBJECTS[q.subject], q.prompt)
            answer = input("解答 > ")
            if answer == ":q":
                return
            now = monotonic()
            attempts.append((q, correct(answer, q.answers), now-last))
            last = now
        clock("筆記", last-start, args.minutes*60)
        for q, ok, seconds in attempts:
            record(db, q, ok, seconds=seconds, mode="written")
            print(q.id, "正解" if ok else "要復習", q.answers[0], q.why)
        print(f"得点 {sum(ok for _, ok, _ in attempts)}/3")


def register(group):
    p = command(group, "written", "東大情報理工を意識した数学3分野のミニ演習", run)
    p.add_argument("--minutes", type=int, default=15)
