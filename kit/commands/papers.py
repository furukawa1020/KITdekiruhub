from datetime import date
from kit.cli import command
from kit.db import connect


def run(args):
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS papers(
            school TEXT, year TEXT, task TEXT, score INTEGER, maximum INTEGER, day TEXT)""")
        if args.entry:
            if len(args.entry) != 4:
                raise ValueError("年度 大問 得点 満点 をすべて指定してください")
            year, task, raw, total = args.entry
            score, maximum = int(raw), int(total)
            if not 0 <= score <= maximum or not 1 <= maximum <= 100000:
                raise ValueError("0〜満点の得点と正の満点を入力してください")
            db.execute("INSERT INTO papers(school,year,task,score,maximum,day) VALUES(?,?,?,?,?,?)",
                       (args.school, year, task, score, maximum, str(date.today())))
        latest = {}
        for r in db.execute("SELECT * FROM papers WHERE school=? ORDER BY rowid", (args.school,)):
            latest[r["year"], r["task"]] = r
        if not latest:
            print("まだ過去問の記録がありません。")
            return
        for (year, task), row in sorted(latest.items(), key=lambda kv: kv[1]["score"]/kv[1]["maximum"]):
            rate = row["score"] / row["maximum"]
            print(year, task, f"{rate:.1%}", row["day"], "再挑戦" if rate < .8 else "確認済")
        points = sum(r["score"] for r in latest.values())
        total = sum(r["maximum"] for r in latest.values())
        print(f"{args.school} 最新解答の合計 {points}/{total}（{points/total:.1%}）")


def register(group):
    p = command(group, "papers", "過去問を学校・年度・大問単位で記録し、弱い順に表示", run)
    p.add_argument("school")
    p.add_argument("entry", nargs="*", metavar="年度 大問 得点 満点")
