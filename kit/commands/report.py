from collections import Counter
from datetime import date, timedelta

from kit.cli import command
from kit.db import connect
from kit.history import history, independent
from .subjects import SUBJECTS


def period(rows, end):
    start = end - timedelta(days=6)
    part = [r for r in rows if str(start) <= r["day"] <= str(end)]
    days = len({r["day"] for r in part})
    seconds = sum(r["seconds"] for r in part)
    wins = sum(map(independent, part))
    print(f"{start}〜{end}  {days}日  {len(part)}回  {seconds//60}分{seconds%60}秒",
          f"自力 {wins/len(part):.0%}" if part else "記録なし")
    return part


def run(args):
    with connect() as db:
        rows = history(db)
    today = date.today()
    before = period(rows, today - timedelta(days=7))
    now = period(rows, today)
    print(f"演習回数の変化 {len(now)-len(before):+d}")
    weak = Counter(r["subject"] for r in now if not independent(r))
    if weak:
        top, n = weak.most_common(1)[0]
        print(f"今週の復習候補 ｜ {SUBJECTS[top]} {n}回。notes で原因を確認しましょう。")
    elif now:
        print("次は未着手の分野を diagnose で試しましょう。")
    else:
        print("まず1問 ｜ coach --minutes 5")


def register(group):
    command(group, "report", "直近7日間を前の7日間と比較（自己評価含む）", run)
