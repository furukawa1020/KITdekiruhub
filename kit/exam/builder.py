"""Build an exam from an ordered set of topics, never from a cached answer."""
import tkinter as tk

from kit.commands.subjects import SUBJECTS
from kit.db import connect
from kit.history import history
from . import TOPICS, question
from .plan import fresh
from . import timed


def duration(keys):
    if not 1 <= len(keys) <= 8 or len(set(keys))!=len(keys) or any(k not in TOPICS for k in keys):
        raise ValueError("異なるテーマを1〜8個選んでください。")
    return sum(TOPICS[k].minutes for k in keys)


def choose(db,keys):
    duration(keys)
    seen = history(db)+timed.views(db)
    return [fresh(k,seen) or question(f"v-x-{k}-0") for k in keys]


def weak(db,day):
    from .notebook import collect
    from collections import defaultdict
    groups = defaultdict(list)
    for item in collect(db,day):
        if item.status!="定着":
            groups[item.key].append(item.due)
    return sorted(groups, key=lambda k:(min(groups[k])>day,-len(groups[k]),min(groups[k]),k))[:8]


class Builder:
    def __init__(self, app):
        from kit.desktop import frame, button, label, face, INK, GREEN, SUB, PAPER, PURPLE
        self.app = app
        box = app.screen("科目を選ぶ","模試を作る","CUSTOM EXAM")
        app.busy = True
        label(box, "1テーマにつき1問、最大8問。未出の問題文を優先します。", 15, SUB)
        self.choices = {key:tk.BooleanVar(app.root) for key in TOPICS}
        self.summary = label(box,"",16,bold=True,pady=8)
        from kit.desktop import entry
        row = frame(box,pady=6)
        label(row,"制限時間（分）",15,side="left")
        self.minutes = entry(row,width=5,padx=(0,8))
        self.minutes.bind("<KeyRelease>",lambda e:self.refresh())
        label(row,"空欄なら目安どおり。1〜120分",14,SUB,side="left")
        self.status = label(box,"",15,PURPLE)
        row = frame(box,pady=4)
        button(row,"選んだ模試を開始",self.start,INK,GREEN)
        button(row,"選択を解除",lambda:self.select([]))
        button(row,"一覧へ戻る",lambda:timed.menu(app))
        quick = frame(box,pady=5)
        button(quick,"苦手から選ぶ",self.recommend)
        button(quick,"リスク評価をすべて",lambda:self.select(
            [k for k,t in TOPICS.items() if t.subject=="risk"]))
        for subject in dict.fromkeys(t.subject for t in TOPICS.values()):
            label(box,SUBJECTS[subject],17,bold=True,pady=(12,4))
            grid = frame(box)
            for col in range(2):
                grid.columnconfigure(col,weight=1,uniform="topics")
            keys = [k for k,t in TOPICS.items() if t.subject==subject]
            for i,key in enumerate(keys):
                topic = TOPICS[key]
                caption = f"{topic.title}（{topic.minutes}分）"
                tk.Checkbutton(grid, text=caption, variable=self.choices[key], command=self.refresh,
                               anchor="w", justify="left", wraplength=205, bg=PAPER, fg=INK,
                               activebackground=PAPER,font=face(15)).grid(row=i//2,column=i%2,sticky="ew")
        self.bottom = label(box,"",16,PURPLE,pady=8)
        button(frame(box,pady=8),"この内容で開始",self.start,INK,GREEN)
        self.refresh()

    def keys(self):
        return [k for k,v in self.choices.items() if v.get()]

    def refresh(self):
        keys = self.keys()
        total = sum(TOPICS[k].minutes for k in keys)
        text = f"選択 {len(keys)} / 8 問　目安 {total}分"
        raw = self.minutes.get().strip()
        if raw.isdecimal() and len(raw)<=3 and 1<=int(raw)<=120:
            text += f"　制限 {int(raw)}分（目安との差 {int(raw)-total:+d}分）"
        self.summary.config(text=text)
        self.bottom.config(text=text)
        self.status.config(text="8問以内にしてください。" if len(keys)>8 else "")

    def select(self,keys):
        for k,v in self.choices.items():
            v.set(k in keys)
        self.refresh()

    def recommend(self):
        from datetime import date
        with connect() as db:
            keys = weak(db,date.today())
        if keys:
            self.select(keys)
            self.status.config(text="復習期日を迎えた分野、未定着の問題が多い分野を優先しました。変更もできます。")
        else:
            self.status.config(text="未定着の問題はありません。練習したい分野を選んでください。")

    def limit(self):
        default = duration(self.keys())
        raw = self.minutes.get().strip()
        if not raw:
            return default
        if not raw.isdecimal() or len(raw)>3 or not 1<=int(raw)<=120:
            raise ValueError("制限時間は1〜120分です。")
        return int(raw)

    def start(self):
        try:
            keys = self.keys()
            timed.Exam(self.app,"custom",keys=keys,limit=self.limit())
        except ValueError as exc:
            self.status.config(text=str(exc))
            self.app.canvas.yview_moveto(0)
