"""Counterexample practice does not execute learner-provided code."""
import tkinter as tk

from kit.db import connect
from .bugs import TASKS, check


def show(app):
    from kit.desktop import frame, label, button, SUB
    box = app.screen("実装と英語", "反例を作る", "DEBUG")
    label(box, "下のコードが間違える入力を考えて、正しい出力を予想しよう。", 16, SUB, pady=10)
    for key, task in TASKS.items():
        button(frame(box, pady=3), task.title, lambda k=key: Exercise(app, k), fill="x", expand=True)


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
        if not result.broken:
            text = f"この入力では両方とも {result.actual}。別の条件を試そう。"
        elif not result.solved:
            text = "反例を発見！ 正しい出力の予想だけ、もう一度手で計算しよう。"
        else:
            text = f"反例を発見！ 正しい出力 {result.expected}　コードの出力 {result.actual}"
        label(self.notes, text, 17, PURPLE, True)
        if result.solved:
            label(self.notes, TASKS[self.key].why, 16, pady=6)
        self.app.root.update_idletasks()
        self.app.canvas.yview_moveto(1)
