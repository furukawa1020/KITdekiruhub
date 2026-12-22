from kit.db import connect

GUIDE = {
    "code": {
        "境界": "要素が1つ、重複、答えがない場合を紙に書き、入力を1つずつ試そう。",
        "方針": "まず小さい入力を全探索し、同じ計算を繰り返す箇所を1つ探そう。",
        "実装": "ループ1回目と最終回の変数を、期待値と並べて追おう。",
        "時間": "次は最初の2分で入力・出力・計算量の上限を書こう。",
    },
    "english": {
        "語彙": "正解を隠し、例文の空欄に入る表現を声に出して思い出そう。",
        "文法": "主語と動詞の組を見つけ、空欄が何を修飾するか説明しよう。",
        "読解": "根拠になった英文を一つ選び、他の選択肢が成立しない条件を説明しよう。",
        "聞き取り": "台本を見ながら一度発音し、次は閉じて同じ一文を書き取ろう。",
    },
}


def classify(db, attempt, subject, cause):
    note = GUIDE[subject][cause]
    db.execute("""CREATE TABLE IF NOT EXISTS notes(
        attempt INTEGER PRIMARY KEY, cause TEXT, note TEXT)""")
    db.execute("INSERT OR REPLACE INTO notes VALUES(?,?,?)", (attempt, cause, note))
    return note


def controls(box, session, q):
    from kit.desktop import frame, button, label, SUB, PURPLE
    if q.subject not in GUIDE:
        return
    label(box, "どこで止まった？　原因を1つ記録できます。", 15, SUB, pady=(18, 5))
    row = frame(box)
    hint = label(box, "", 15, PURPLE, True, pady=6)

    def choose(cause):
        with connect() as db:
            text = classify(db, session.attempt, q.subject, cause)
        hint.config(text="記録済み　" + text)

    for cause in GUIDE[q.subject]:
        button(row, cause, lambda c=cause: choose(c))
