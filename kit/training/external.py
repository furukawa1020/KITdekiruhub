"""Actual external results, kept distinct from in-app mock scores."""
from datetime import date
from math import isfinite

from kit.commands.scores import load, update
from kit.db import connect


def value(widget):
    raw = widget.get().strip()
    if not raw:
        return None
    try:
        number = float(raw)
        if isfinite(number) and number >= 0:
            return number
    except ValueError:
        pass
    raise ValueError("点数は0以上の数値で入力してください。")


class Results:
    def __init__(self, app, scale="TOEIC-LR"):
        from kit.desktop import frame, label, entry, button, rule, PURPLE, INK, GREEN, SUB
        self.app = app
        self.scale = scale
        box = app.screen("学習記録", "英語試験の実測値", "SCORES")
        label(box, "尺度ごとに記録します。アプリ内の模試からの換算は行いません。", 15, SUB)
        row = frame(box, pady=10)
        for key in ("TOEIC-LR", "TOEFL-120", "TOEFL-6"):
            button(row, key, lambda k=key: Results(app, k))
        with connect() as db:
            rows, goal = load(db, scale)
        label(box, scale, 20, PURPLE, True)
        if rows:
            last = rows[-1][1]
            diff = f"　目標まで {max(0, goal-last):g} 点" if goal is not None else ""
            delta = f"　前回比 {last-rows[-2][1]:+g}" if len(rows) > 1 else ""
            label(box, f"直近 {last:g} 点{delta}{diff}", 17, bold=True)
        else:
            label(box, "この尺度の得点は未登録です。", 15, SUB)
        import tkinter as tk
        row = frame(box, pady=(12, 0))

        def field(title, initial, width):
            column = tk.Frame(row, bg=row["bg"])
            column.pack(side="left", padx=(0, 8))
            label(column, title, 15, SUB, pady=(0, 4))
            return entry(column, initial, width)

        self.day = field("受験日（年-月-日）", str(date.today()), 17)
        self.score = field("得点", "", 10)
        self.goal = field("目標", f"{goal:g}" if goal is not None else "", 10)
        button(row, "保存", self.save, INK, GREEN, anchor="s")
        label(box, "得点が空欄なら目標のみ更新。得点を入力すると履歴に追記します。", 14, SUB, pady=6)
        rule(box)
        for stamp, score in reversed(rows):
            label(box, f"{stamp}　　 {score:g} 点", 16, pady=3)
        button(frame(box, pady=14), "記録へ戻る", app.progress)

    def save(self):
        score, goal = value(self.score), value(self.goal)
        if score is None and goal is None:
            raise ValueError("得点または目標を入力してください。")
        try:
            stamp = date.fromisoformat(self.day.get().strip())
        except ValueError:
            raise ValueError("受験日を YYYY-MM-DD 形式で入力してください。") from None
        with connect() as db:
            update(db, self.scale, score, goal, str(stamp))
        Results(self.app, self.scale)
