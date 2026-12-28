"""Read, decide, and point to one piece of evidence."""
import tkinter as tk
from datetime import date

from kit.db import connect
from .reading import ITEMS
from . import readlog


def show(app):
    from kit.desktop import frame, button, label, SUB
    box = app.screen("実装と英語", "根拠付き読解", "READING")
    label(box, "答えと、それを最も直接裏付ける文を一つずつ選びます。", 16, SUB, pady=6)
    with connect() as db:
        next_key = readlog.ordered(db)[0]
    actions = frame(box, pady=8)
    button(actions, "記録を見る", lambda: report(app))
    button(actions, "次の1問", lambda: Reader(app, next_key))
    button(actions, "読解3問", lambda: start_set(app))
    for key, item in ITEMS.items():
        if key.endswith("-1"):
            row = frame(box, pady=5)
            label(row, item.title, 16, bold=True)
            row = frame(box, pady=3)
        button(row, "設問 " + key[-1], lambda k=key: Reader(app, k))


class Reader:
    def __init__(self, app, key, remaining=(), completed=()):
        self.remaining, self.completed = remaining, completed
        from kit.desktop import frame, button, label, face, INK, GREEN, SUB, PAPER
        self.app, self.key = app, key
        self.item = item = ITEMS[key]
        self.done = False
        box = app.screen("実装と英語", item.title, "READING    /    根拠付き読解")
        app.busy = True
        if remaining or completed:
            label(box, f"{len(completed)+1} / {len(completed)+len(remaining)+1} 問", 15, SUB)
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
        with connect() as db:
            readlog.save(db, self.key, self.result)
        self.done = True
        self.feedback(choice, line)

    def feedback(self, choice, line):
        from kit.desktop import frame, label, button, PURPLE
        correct, supported = self.result
        title = { (True, True): "答えも根拠も正解", (True, False): "答えは正解。根拠を再確認",
                  (False, True): "根拠は正解。意味を再確認", (False, False): "答えと根拠を再確認" }
        box = self.app.screen("実装と英語", title[self.result], "READING")
        item = self.item
        label(box, f"答え　{choice} → {item.answer}　　根拠　文 {line} → 文 {item.citation}", 17, PURPLE)
        label(box, item.lines[item.citation-1], 18, bold=True, pady=12)
        label(box, item.prompt, 17)
        label(box, "あなたの選択　" + item.choices["ABC".index(choice)], 16, pady=(10, 0))
        if not correct:
            label(box, "正答　" + item.choices["ABC".index(item.answer)], 16, PURPLE, True)
        label(box, item.feedback["ABC".index(choice)], 17, pady=10)
        if not supported:
            label(box, "選んだ文　" + item.lines[line-1], 16)
            label(box, "正しい根拠の文で、設問の条件に対応する部分を探しましょう。", 15, PURPLE, pady=6)
        done = self.completed + ((self.key, self.result),)
        row = frame(box, pady=12)
        if self.remaining:
            button(row, "次の文章へ", lambda: Reader(self.app, self.remaining[0], self.remaining[1:], done))
        elif self.completed:
            label(box, f"今回の{len(done)}問　両方正解 {sum(all(pair) for _, pair in done)}問", 18, bold=True)
            for key, (right, cited) in done:
                label(box, f"{ITEMS[key].title}　答え {'○' if right else '×'}　根拠 {'○' if cited else '×'}", 16)
        button(row, "読解の一覧へ", lambda: show(self.app))
        from . import coach
        button(row, "今日のコーチ", lambda: coach.show(self.app))


def start_set(app):
    with connect() as db:
        keys = readlog.trio(db)
    return Reader(app, keys[0], keys[1:])


def report(app):
    from kit.desktop import frame, label, button, SUB, PURPLE
    with connect() as db:
        counts, retry = readlog.breakdown(db)
    box = app.screen("学習記録", "読解の答えと根拠", "READING")
    label(box, f"各設問の最新結果　{sum(counts.values())} / {len(ITEMS)} 問に解答済み", 15, SUB)
    for code, title in [((True, True), "両方正解"), ((True, False), "答えのみ正解"),
                        ((False, True), "根拠のみ正解"), ((False, False), "両方を再確認")]:
        label(box, f"{title}　{counts[code]} 問", 17, PURPLE, True, pady=5)
    button(frame(box, pady=12), "読解の一覧へ", lambda: show(app))
    if retry:
        label(box, "もう一度試す", 17, bold=True)
    for key in retry:
        item = ITEMS[key]
        label(box, item.prompt, 16, pady=(8, 4))
        button(frame(box), item.title + " を解く", lambda k=key: Reader(app, k))
