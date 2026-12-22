from datetime import date, timedelta
import sys

from kit.db import connect
from kit.history import history
from kit.commands.budget import minutes
from kit.commands.deadlines import show
from kit.commands.targets import targets
from kit.commands.today import plan

ACTIONS = {
    "1": ("今日の演習", ["coach"]),
    "2": ("5分だけ", ["coach", "--minutes", "5"]),
    "3": ("基礎診断", ["diagnose"]),
    "4": ("復習", ["review", "--start"]),
    "5": ("研究面接", ["oral"]),
    "6": ("今週の記録", ["report"]),
    "7": ("併願設定", ["setup"]),
    "8": ("全コマンド", ["--help"]),
}


def landing():
    from kit.cli import main
    today = date.today()
    print(f"\nKIT ｜ 情報系の院試コーチ    {today}")
    with connect() as db:
        schools = targets(db)
        records = history(db)
        print(f"今日の枠 {minutes(db, today)}分　　演習記録 {len(records)}件")
        if not schools:
            print("最初は 7 で併願設定。未定なら 3 で基礎診断から。")
        for name, exam in schools:
            if not exam or exam >= str(today):
                print("  ", name, f"あと{(date.fromisoformat(exam)-today).days}日" if exam else "日程未定")
        show(db, today, today + timedelta(days=7))
        candidates = plan(db, today)
        if candidates:
            q, why = candidates[0]
            print(f"\n次の1問 ｜ {q.id}・{q.mins}分  {why}\n{q.prompt.splitlines()[0]}")
        else:
            print("今日の枠での演習はここまで。")
    print()
    for key, (label, args) in ACTIONS.items():
        print(f"  {key}  {label:<10}  python -m kit {' '.join(args)}")
    if not sys.stdin.isatty():
        return 0
    while True:
        choice = input("\n番号を選択（Enterで終了）> ").strip()
        if choice in ("", "q", "0"):
            return 0
        if choice in ACTIONS:
            return main(ACTIONS[choice][1])
