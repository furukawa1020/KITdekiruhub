"""Short academic English drills with immediate feedback and local history."""
from datetime import date
from random import shuffle

from kit.db import connect
from .academic_items import LESSONS


def records(db):
    db.execute("""CREATE TABLE IF NOT EXISTS academic_log(
        id INTEGER PRIMARY KEY, day TEXT NOT NULL, unit TEXT NOT NULL,
        item INTEGER NOT NULL, correct INTEGER NOT NULL)""")
    return db.execute("SELECT * FROM academic_log ORDER BY id").fetchall()


def progress(db):
    last = {(r["unit"], r["item"]): r for r in records(db)}
    return {name: [last.get((name,i)) for i in range(len(items))]
            for name, items in LESSONS.items()}


def menu(app):
    from kit.desktop import frame, button, label, SUB, GREEN, INK
    from .hub import show
    box = app.screen("実装と英語", "研究英語の3問", "ACADEMIC ENGLISH")
    label(box, "場面に合う表現を選びます。回答ごとに理由を読み、誤答だけを復習できます。", 16, SUB)
    label(box, "数値は各問の直近の結果です。例文の手続きや研究は架空です。", 15, SUB, pady=5)
    with connect() as db:
        current = progress(db)
    for name, rows in current.items():
        failed = [i for i,r in enumerate(rows) if r and not r["correct"]]
        count = sum(r is not None for r in rows)
        label(box, f"{name}　解答 {count}/3　正解 {count-len(failed)}/3", 17, bold=True, pady=(15,3))
        line = frame(box)
        button(line, "3問を始める", lambda key=name: Round(app, key), INK, GREEN)
        if failed:
            button(line, "誤答だけ復習", lambda key=name, ids=failed: Round(app, key, ids))
    button(frame(box, pady=14), "英語一覧に戻る", lambda: show(app))


class Round:
    def __init__(self, app, name, ids=None):
        self.app, self.name = app, name
        self.ids = list(range(3)) if ids is None else list(ids)
        self.answers = []
        self.ask()

    def ask(self):
        from kit.desktop import frame, button, label, SUB
        self.index = self.ids[len(self.answers)]
        prompt, choices, _ = LESSONS[self.name][self.index]
        self.ready = True
        box = self.app.screen("実装と英語", self.name, "ACADEMIC ENGLISH")
        self.app.busy = True
        label(box, f"{len(self.answers)+1} / {len(self.ids)} 問", 15, SUB)
        label(box, prompt, 19, bold=True, pady=12)
        order = list(range(3))
        shuffle(order)
        for i in order:
            control = button(frame(box, pady=5), choices[i], lambda pos=i: self.answer(pos))
            control.configure(wraplength=425, anchor="w", justify="left")
        button(frame(box, pady=12), "研究英語の一覧へ", lambda: menu(self.app))

    def answer(self, pos):
        from kit.desktop import frame, button, label, PURPLE, INK, GREEN, SUB
        if not self.ready:
            return
        prompt, choices, why = LESSONS[self.name][self.index]
        ok = pos==0
        with connect() as db:
            records(db)
            db.execute("INSERT INTO academic_log(day,unit,item,correct) VALUES(?,?,?,?)",
                       (str(date.today()),self.name,self.index,ok))
        self.ready = False
        self.answers.append(ok)
        box = self.app.screen("実装と英語", "正解です。" if ok else "もう一度確認", "ACADEMIC ENGLISH")
        label(box, prompt, 16, SUB, pady=6)
        if not ok:
            label(box, "選んだ表現　"+choices[pos], 16, SUB, pady=6)
        label(box, "正答　"+choices[0], 18, PURPLE, True, pady=8)
        label(box, why, 17)
        if len(self.answers) < len(self.ids):
            self.app.busy = True
            button(frame(box, pady=12), "次の英文へ", self.ask, INK, GREEN)
        else:
            label(box, f"今回の正解　{sum(self.answers)} / {len(self.ids)} 問", 18, bold=True, pady=12)
            failed = [i for i,ok in zip(self.ids,self.answers) if not ok]
            if failed:
                button(frame(box, pady=6), "誤答だけ復習", lambda: Round(self.app, self.name, failed))
        button(frame(box, pady=6), "研究英語の一覧へ", lambda: menu(self.app))
