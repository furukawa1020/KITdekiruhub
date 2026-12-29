"""Counterexample practice does not execute learner-provided code."""
import tkinter as tk

from kit.db import connect
from .bugs import TASKS, check


def show(app):
    from kit.desktop import frame, label, button, SUB
    box = app.screen("実装と英語", "反例を作る", "DEBUG")
    label(box, "下のコードが間違える入力を考えて、正しい出力を予想しよう。", 16, SUB, pady=10)
    with connect() as db:
        progress = stats(db)
        upcoming = next_task(db)
    button(frame(box, pady=6), "次のおすすめ　" + TASKS[upcoming].title, lambda: Exercise(app, upcoming))
    for key, task in TASKS.items():
        tries, hits, wins = progress.get(key, (0, 0, 0))
        title = f"{task.title}　試行 {tries}　発見 {hits}　予測も正解 {wins}"
        button(frame(box, pady=3), title, lambda k=key: Exercise(app, k), fill="x", expand=True)


class Exercise:
    def __init__(self, app, key):
        from kit.desktop import frame, label, entry, button, SUB, INK, GREEN
        self.app, self.key = app, key
        task = TASKS[key]
        box = app.screen("実装と英語", task.title, "DEBUG    /    反例を作る")
        app.busy = True
        label(box, task.prompt, 17, bold=True, pady=6)
        label(box, "このコードが間違う入力を探そう。整数の範囲は −99〜99。", 14, SUB)
        code = tk.Label(box, text=task.snippet, font=("Consolas", -16), fg="white", bg=INK,
                        justify="left", anchor="w", padx=12, pady=10)
        code.pack(fill="x", pady=8)
        code.bind("<Configure>", lambda e: code.configure(wraplength=max(e.width-28, 120)))
        label(box, "自分の入力", 14, SUB)
        self.data = entry(frame(box, pady=4), fill="x", expand=True)
        label(box, "本来の正しい出力（整数）", 14, SUB)
        row = frame(box, pady=4)
        self.guess = entry(row, width=10, padx=(0, 10))
        button(row, "確かめる", self.submit, INK, GREEN)
        button(row, "一覧", lambda: show(app))
        self.data.bind("<Return>", lambda e: self.guess.focus_set())
        self.guess.bind("<Return>", lambda e: self.submit())
        self.data.focus_set()
        self.notes = frame(box, pady=6)

    def submit(self):
        from kit.desktop import label, PURPLE
        for w in self.notes.winfo_children():
            w.destroy()
        try:
            result = check(self.key, self.data.get(), self.guess.get())
        except ValueError as exc:
            label(self.notes, str(exc), 16, PURPLE)
            return
        with connect() as db:
            save(db, self.key, result)
        if not result.broken:
            text = f"この入力では両方とも {result.actual}。別の条件を試そう。"
        elif not result.solved:
            text = "反例を発見！ 正しい出力の予想だけ、もう一度手で計算しよう。"
        else:
            text = f"反例を発見！ 正しい出力 {result.expected}　コードの出力 {result.actual}"
        label(self.notes, text, 17, PURPLE, True)
        if result.solved:
            label(self.notes, TASKS[self.key].why, 16, pady=6)
            from kit.desktop import frame, button
            with connect() as db:
                task, caption = related(db, self.key)
            button(frame(self.notes), f"{caption}　約{task.mins}分",
                   lambda: self.app.single(task, "反例から実装へ"))
        from kit.desktop import frame, button
        from . import coach
        button(frame(self.notes, pady=6), "今日のコーチ", lambda: coach.show(self.app))
        self.app.root.update_idletasks()
        self.app.canvas.yview_moveto(1)


def stats(db):
    db.execute("""CREATE TABLE IF NOT EXISTS bug_log(
        id INTEGER PRIMARY KEY, day TEXT, topic TEXT, broken INTEGER, solved INTEGER)""")
    return {key: (tries, hits, wins) for key, tries, hits, wins in
            db.execute("SELECT topic,COUNT(*),SUM(broken),SUM(solved) FROM bug_log GROUP BY topic")}


def save(db, key, result, day=None):
    from datetime import date
    stats(db)
    db.execute("INSERT INTO bug_log(day,topic,broken,solved) VALUES (?,?,?,?)",
               (str(day or date.today()), key, result.broken, result.solved))


def next_task(db):
    progress = stats(db)
    return min(TASKS, key=lambda key: (bool(progress.get(key, (0, 0, 0))[2]),
                                      progress.get(key, (0,))[0]))


def related(db, key):
    from kit.bank import bank
    from .blind import pick
    from .skills import skill
    key = TASKS[key].skill
    q = pick(db, "code", 30, group=key)
    if q:
        return q, "未表示の実装へ"
    group = [item for item in bank().values()
             if item.subject == "code" and skill(item.id, item.subject) == key]
    return min(group, key=lambda item: item.mins), "既習の実装へ"
