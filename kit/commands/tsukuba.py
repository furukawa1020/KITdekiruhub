from time import monotonic

from kit.cli import command
from kit.db import connect
from kit.history import record
from kit.mock import clock, select
from .subjects import SUBJECTS


def run(args):
    with connect() as db:
        items = select(db, ["analysis", "linear", "logic", "trace"])
        print("情報理工の口述練習 ｜ 独自問題4問。手元に紙を用意してください。")
        if input("15分の準備を開始 Enter / :q 終了 > ") == ":q":
            return
        start = monotonic()
        for q in items:
            print(f"\n{SUBJECTS[q.subject]}\n{q.prompt}")
        if input("準備ができたらEnter > ") == ":q":
            return
        prep = monotonic() - start
        clock("準備", prep, 900)
        print("2分間で4問の答えを口頭で説明してください。")
        start = monotonic()
        if input("説明を終えたらEnter > ") == ":q":
            return
        spoken = monotonic() - start
        clock("口述", spoken, 120)
        for q in items:
            print(q.id, q.answers[0], q.why)
            while True:
                rating = input("自己評価 1 正解 / 0 要復習 / :q 終了 > ")
                if rating in ("0", "1", ":q"):
                    break
            if rating == ":q":
                return
            record(db, q, rating == "1", seconds=(prep+spoken)/len(items),
                   mode="tsukuba/自己評価")


def register(group):
    command(group, "tsukuba", "筑波・情報理工の口述練習（準備15分＋回答2分）", run)
