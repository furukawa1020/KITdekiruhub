"""Read, decide, and point to one piece of evidence."""
import tkinter as tk
from datetime import date

from kit.db import connect
from .reading import ITEMS


def show(app):
    from kit.desktop import frame, button, label, SUB
    box = app.screen("実装と英語", "根拠付き読解", "READING")
    label(box, "答えと、それを最も直接裏付ける文を一つずつ選びます。", 16, SUB, pady=6)
    for key, item in ITEMS.items():
        if key.endswith("-1"):
            row = frame(box, pady=5)
            label(row, item.title, 16, bold=True)
            row = frame(box, pady=3)
        button(row, "設問 " + key[-1], lambda k=key: Reader(app, k))


class Reader:
    def __init__(self, app, key):
        from kit.desktop import frame, button, label, face, INK, GREEN, SUB, PAPER
        self.app, self.key = app, key
        self.item = item = ITEMS[key]
        self.done = False
        box = app.screen("実装と英語", item.title, "READING    /    根拠付き読解")
        app.busy = True
        for i, line in enumerate(item.lines, 1):
            label(box, f"{i}.  {line}", 17, pady=3)
        label(box, item.prompt, 18, bold=True, pady=(14, 6))
        self.answer = tk.StringVar(app.root, value="-")
        self.line = tk.IntVar(app.root, value=0)
        for letter, value in zip("ABC", item.choices):
            tk.Radiobutton(box, variable=self.answer, value=letter, text=f"{letter}　{value}",
                           anchor="w", bg=PAPER, fg=INK, font=face(16), wraplength=440,
                           justify="left").pack(fill="x", pady=2)
        label(box, "答えの根拠となる文番号", 15, SUB, pady=(10, 5))
        row = frame(box)
        for i in range(1, len(item.lines)+1):
            tk.Radiobutton(row, variable=self.line, value=i, text=str(i), font=face(17, True),
                           bg=PAPER, fg=INK).pack(side="left", padx=(0, 12))
        row = frame(box, pady=12)
        button(row, "答えと根拠を採点", self.submit, INK, GREEN)
        button(row, "一覧へ", lambda: show(app))
        self.error = label(box, "", 15, SUB)

    def submit(self):
        if self.done:
            return
        choice, line = self.answer.get(), self.line.get()
        try:
            self.result = self.item.grade(choice, line)
        except ValueError as exc:
            self.error.config(text=str(exc))
            self.app.root.update_idletasks()
            self.app.canvas.yview_moveto(1)
            return
        self.done = True
        self.feedback(choice, line)

    def feedback(self, choice, line):
        from kit.desktop import frame, label, button, PURPLE
        correct, supported = self.result
        box = self.app.screen("実装と英語", "両方正解" if correct and supported else "根拠を確認", "READING")
        item = self.item
        label(box, f"答え　{choice} → {item.answer}　　根拠　文 {line} → 文 {item.citation}", 17, PURPLE)
        label(box, item.lines[item.citation-1], 18, bold=True, pady=12)
        button(frame(box, pady=12), "読解の一覧へ", lambda: show(self.app))
