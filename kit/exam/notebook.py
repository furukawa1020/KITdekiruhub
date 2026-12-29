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
    def key(self):
        return parse(self.qid)[0]

    @property
    def topic(self):
        return TOPICS[self.key]

    @property
    def status(self):
        return "支援あり" if self.rows[-1]["ok"] else "誤答"


def collect(db, day):
    groups = defaultdict(list)
    for row in attempts(history(db), day):
        groups[row["qid"]].append(row)
    return [Item(qid, rows) for qid, rows in groups.items() if not independent(rows[-1])]


def show(app):
    from kit.desktop import frame, button, label, rule, SUB, PURPLE
    box = app.screen("学習記録", "数値問題の復習ノート", "REVIEW")
    with connect() as db:
        items = collect(db, date.today())
    label(box, "誤答とヒントを使った問題を、問題番号ごとにまとめています。", 15, SUB)
    label(box, f"対象　{len(items)}問", 17, bold=True, pady=8)
    for item in items:
        rule(box)
        label(box, f"{SUBJECTS[item.topic.subject]}　{item.topic.title}　{item.status}", 17, PURPLE, True)
        label(box, f"{item.qid}　最終解答 {item.rows[-1]['day']}", 15, SUB)
        label(box, question(item.qid).prompt, 16, pady=5)
        actions = frame(box, pady=5)
        button(actions, "白紙から再挑戦", lambda qid=item.qid: app.single(question(qid), "復習ノートから"))
