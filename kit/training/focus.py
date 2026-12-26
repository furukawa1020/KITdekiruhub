from datetime import date

from kit.bank import bank
from kit.db import connect
from kit.history import history
from .priority import review_queue
from .skills import skill, name


def show(app):
    from kit.desktop import frame, button, label, rule, SUB, INK, GREEN
    with connect() as db:
        rows = history(db)
        items = bank()
        queue = review_queue(db, rows, date.today(), items)
    box = app.screen("実装と英語", "今日の重点復習", "REVIEW")
    label(box, "前日までの記録から選びました。今日取り組んだ問題は除きます。", 15, SUB)
    if not queue:
        label(box, "今は重点復習がありません。新しい問題も試せます。", 17, pady=14)
        button(frame(box), "集中練習を始める", app.train, INK, GREEN)
    for key, reason in queue.items():
        q = items[key]
        rule(box)
        label(box, f"{name(skill(key, q.subject))}　／　{reason}　／　約{q.mins}分", 17, bold=True)
        label(box, q.prompt.splitlines()[0], 15, SUB, pady=8)
        button(frame(box), f"{key.upper()} を解く", lambda item=q, why=reason: app.single(item, why), INK, GREEN)
