from kit.cli import command
from kit.db import connect

QUESTIONS = {
    "why": "誰の、どんな困りごとを研究しますか？",
    "gap": "どの先行研究に何が残っていますか？",
    "question": "どんな結果なら予想が外れたと言えますか？",
    "method": "何を操作し、何を観察しますか？",
    "baseline": "最も強い比較対象は何ですか？",
    "metric": "成功をどの指標で測りますか？",
    "limit": "どんな条件では結論が成り立ちませんか？",
    "ethics": "参加者の負担とデータの扱いをどう説明しますか？",
    "fit": "志望研究室のどの成果にどうつなげますか？",
    "timeline": "修士の最初の半年で何を検証しますか？",
}


def draft(db, name):
    db.execute("""CREATE TABLE IF NOT EXISTS drafts(
        name TEXT, field TEXT, body TEXT, PRIMARY KEY(name,field))""")
    return dict(db.execute("SELECT field,body FROM drafts WHERE name=?", (name,)))


def run(args):
    with connect() as db:
        draft(db, args.name)
        if args.field:
            print(QUESTIONS[args.field])
            value = input("メモ（空欄なら変更なし）> ").strip()
            if value:
                db.execute("INSERT OR REPLACE INTO drafts VALUES(?,?,?)",
                           (args.name, args.field, value))
        values = draft(db, args.name)
        for key, question in QUESTIONS.items():
            print(f"{key:10}", values.get(key, "未記入 ｜ " + question))
        missing = next((k for k in QUESTIONS if k not in values), None)
        if missing:
            print(f"次は {missing} ｜ {QUESTIONS[missing]}")
        else:
            print("全項目を記入済み。声に出して一貫性を確かめましょう。")


def register(group):
    p = command(group, "research", "研究計画の下書きと不足項目の確認", run)
    p.add_argument("field", nargs="?", choices=QUESTIONS)
    p.add_argument("--name", default="default", help="研究計画を区別する名前")
