from datetime import date

from kit.cli import command
from kit.db import connect
from .budget import minutes, set_time
from .profiles import TRACKS, apply
from .targets import show


def run(args):
    print("KIT ｜ 併願設定　　学習記録はこの端末に保存します。")
    print("2027年度の要項を参考にした練習配分です。受験年度の最新要項は profile から確認。")
    options = {str(i): key for i, key in enumerate(TRACKS, 1)}
    for number, key in options.items():
        print(number, TRACKS[key][0])
    raw = input("追加する番号（複数は 1,2,3 / Enterで現状維持）> ")
    choices = list(dict.fromkeys(raw.replace("、", " ").replace(",", " ").split()))
    if any(choice not in options for choice in choices):
        raise ValueError("一覧から番号を選んでください")
    selections = {}
    for choice in choices:
        key = options[choice]
        value = input(f"{TRACKS[key][0]} の試験日 YYYY-MM-DD（未定・変更なしはEnter）> ").strip()
        selections[key] = date.fromisoformat(value).isoformat() if value else None
    with connect() as db:
        current = minutes(db, date.today())
        value = input(f"1日の基本時間を何分にしますか？（今日は{current}分、変更なしはEnter）> ").strip()
        if value:
            set_time(db, int(value))
        for key, exam in selections.items():
            apply(db, key, exam)
        show(db, date.today())
    print("初回診断は python -m kit diagnose ｜ 今日の演習は python -m kit coach")


def register(group):
    command(group, "setup", "併願先・日程・学習時間を対話で設定", run)
