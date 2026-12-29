"""Review numerical problems without revealing the answer before a retry."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from kit.commands.subjects import SUBJECTS
from kit.db import connect
from kit.history import history, independent
from . import TOPICS, parse, question
from .plan import attempts


@dataclass
class Item:
    qid: str
    rows: list

    @property
    def due(self):
        from datetime import timedelta
        from kit.commands.review import schedule
        if self.status == "仮合格":
            return date.fromisoformat(self.last_miss)+timedelta(days=1)
        return schedule(self.rows)[self.qid]

    @property
    def key(self):
        return parse(self.qid)[0]

    @property
    def topic(self):
        return TOPICS[self.key]

    @property
    def status(self):
        if independent(self.rows[-1]):
            return "定着" if self.rows[-1]["day"] > self.last_miss else "仮合格"
        return "支援あり" if self.rows[-1]["ok"] else "誤答"

    @property
    def last_miss(self):
        return next(r["day"] for r in reversed(self.rows) if not independent(r))


def collect(db, day):
    groups = defaultdict(list)
    for row in attempts(history(db), day):
        groups[row["qid"]].append(row)
    return [Item(qid, rows) for qid, rows in groups.items() if any(not independent(r) for r in rows)]


CAUSES = ("未分類", "公式の選択", "計算ミス", "条件の読み違い", "時間不足", "方針が立たない", "その他")


def notes(db):
    db.execute("""CREATE TABLE IF NOT EXISTS numeric_notes(
        qid TEXT PRIMARY KEY, cause TEXT NOT NULL, memo TEXT NOT NULL)""")
    return {r["qid"]:(r["cause"],r["memo"]) for r in db.execute("SELECT * FROM numeric_notes")}


def edit(app, qid, back):
    from tkinter import ttk
    from kit.desktop import frame, button, label, entry, PURPLE
    box = app.screen("学習記録", "失点原因を残す", "REVIEW")
    app.busy = True
    label(box, question(qid).prompt, 16, pady=8)
    with connect() as db:
        cause, value = notes(db).get(qid, (CAUSES[0],""))
    choice = ttk.Combobox(box, values=CAUSES, state="readonly")
    choice.set(cause)
    choice.pack(anchor="w")
    label(box, "次に試すこと（200字まで）", 16, bold=True, pady=8)
    field = entry(frame(box), value, expand=True, fill="x")
    error = label(box, "", 15, PURPLE)

    def save():
        body = field.get().strip()
        if len(body)>200:
            error.configure(text="メモは200字以内です。")
            return
        with connect() as db:
            db.execute("INSERT OR REPLACE INTO numeric_notes(qid,cause,memo) VALUES(?,?,?)",
                       (qid,choice.get(),body))
        back()

    row = frame(box, pady=10)
    button(row, "ノートを保存", save)
    button(row, "編集をやめる", back)


def filter_row(box, title, choices, current, change):
    from tkinter import ttk
    from kit.desktop import frame, label
    row = frame(box, pady=3)
    label(row, title, 15, side="left", padx=(0,8))
    labels = [f"{name}（{count}問）" for _,name,count in choices]
    field = ttk.Combobox(row, state="readonly", values=labels, width=32)
    field.current(next((i for i,v in enumerate(choices) if v[0]==current),0))
    field.pack(side="left")
    field.bind("<<ComboboxSelected>>", lambda e: change(choices[field.current()][0]))


def show(app, mastered=False, subject=None, reason=None, due_only=False):
    from kit.desktop import frame, button, label, rule, SUB, PURPLE
    box = app.screen("学習記録", "数値問題の復習ノート", "REVIEW")
    with connect() as db:
        items = collect(db, date.today())
        info = notes(db)
        from .timed import views
        seen = history(db)+views(db)
    back = lambda: show(app, mastered, subject, reason, due_only)
    label(box, "誤答とヒントを使った問題を、問題番号ごとにまとめています。", 15, SUB)
    settled = sum(item.status == "定着" for item in items)
    label(box, "同日中の自力正解は仮合格。つまずいた日より後に自力で解けたら定着です。", 15, SUB)
    title = "未定着に戻る" if mastered else f"定着した問題　{settled}問"
    button(frame(box, pady=6), title, lambda: show(app, not mastered))
    items = [item for item in items if (item.status == "定着") == mastered]
    if not mastered:
        items.sort(key=lambda x:(x.due,x.qid))
        due = [item for item in items if item.due <= date.today()]
        title = "期限を問わず表示" if due_only else f"今日までの復習　{len(due)}問"
        button(frame(box, pady=6), title, lambda: show(app, False, subject, reason, not due_only))
        if due_only:
            items = due
    subjects = list(dict.fromkeys(t.subject for t in TOPICS.values()))
    options = [(k,SUBJECTS[k],sum(v.topic.subject==k for v in items)) for k in subjects]
    filter_row(box, "科目", [(None,"全科目",len(items))]+options,
               subject, lambda key: show(app, mastered, key, reason, due_only))
    if subject:
        items = [v for v in items if v.topic.subject==subject]
    def category(v):
        return info.get(v.qid,(CAUSES[0],""))[0]

    counts = [(k,k,sum(category(v)==k for v in items)) for k in CAUSES]
    filter_row(box, "原因", [(None,"全原因",len(items))]+counts,
               reason, lambda key: show(app, mastered, subject, key, due_only))
    if reason:
        items = [v for v in items if category(v)==reason]
    label(box, f"対象　{len(items)}問", 17, bold=True, pady=8)
    from .plan import fresh
    alternatives = {}
    for item in items:
        rule(box)
        label(box, f"{SUBJECTS[item.topic.subject]}　{item.topic.title}　{item.status}", 17, PURPLE, True)
        label(box, f"{item.qid}　最終解答 {item.rows[-1]['day']}", 15, SUB)
        label(box, question(item.qid).prompt, 16, pady=5)
        if not mastered:
            label(box, f"次の復習　{item.due}", 15, SUB)
        actions = frame(box, pady=5)
        button(actions, "白紙から再挑戦", lambda qid=item.qid: app.single(question(qid), "復習ノートから"))
        button(actions, "原因とメモ", lambda q=item.qid: edit(app, q, back))
        cause,memo = info.get(item.qid, (CAUSES[0],""))
        label(box, f"{cause}　{memo}", 15, SUB)
        misses = sum(not independent(row) for row in item.rows)
        button(actions, f"つまずき {misses}回", lambda v=item: timeline(app,v,back))
        if item.key not in alternatives:
            alternatives[item.key] = fresh(item.key, seen)
        other = alternatives[item.key]
        if other:
            button(frame(box, pady=3), "同じテーマの別問題", lambda q=other: app.single(q, "復習ノートの類題"))
        else:
            label(box, "このテーマには新しい条件の候補がありません。", 15, SUB)


def timeline(app, item, back):
    from kit.desktop import frame, button, label, SUB
    box = app.screen("学習記録", "解き直しの推移", "REVIEW")
    label(box, question(item.qid).prompt, 17, bold=True, pady=8)
    button(frame(box, pady=8), "ノートに戻る", back)
    for i,row in enumerate(item.rows,1):
        status = "自力正解" if independent(row) else "支援あり" if row["ok"] else "誤答"
        duration = f"{row['seconds']}秒" if row["seconds"] else "1秒未満または未計測"
        label(box, f"{i}回目　{row['day']}　{status}　{duration}", 16, SUB, pady=4)
