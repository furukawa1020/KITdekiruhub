"""Keep a session separate from other attempts on the same day."""
from datetime import timedelta

from kit.bank import bank
from kit.commands.review import schedule
from kit.commands.subjects import SUBJECTS
from kit.db import connect
from kit.history import history, independent
from kit.variations import add_seen


def recap(session, rows):
    dates = schedule(rows)
    items = add_seen(bank(), rows)
    recent = [r for r in rows if r["id"] in session.finished]
    scored = [r for r in recent if "自己評価" not in r["mode"]]
    due = sorted({r["qid"] for r in recent if r["qid"] in items}, key=lambda k: (dates[k], k))
    return dict(unaided=sum(map(independent, scored)),
                assisted=sum(bool(r["ok"] and r["helped"]) for r in scored),
                missed=sum(not r["ok"] for r in scored),
                self_rated=len(recent)-len(scored),
                next_review=(items[due[0]], dates[due[0]]) if due else None)


def show(app):
    from kit.desktop import frame, label, button, INK, GREEN, PURPLE, SUB, rule
    s = app.session
    with connect() as db:
        info = recap(s, history(db))
    box = app.screen("", "ここまでの記録", "SESSION")
    label(box, f"自力正解 {info['unaided']} 問　　支援ありで正解 {info['assisted']} 問　　"
               f"誤答 {info['missed']} 問", 19, bold=True)
    if info["self_rated"]:
        label(box, f"自己評価は別に {info['self_rated']} 問", 16, SUB, pady=6)
    if info["next_review"]:
        q, when = info["next_review"]
        rule(box)
        prefix = "明日" if when == s.day+timedelta(days=1) else "次の復習"
        label(box, f"{prefix}　{when.month}月{when.day}日　／　{SUBJECTS[q.subject]}　"
                   f"{q.id.upper()}　約 {q.mins} 分", 17, PURPLE, True)
        label(box, q.prompt.splitlines()[0], 19, bold=True, pady=10)
        label(box, "「復習する」を開いて、前の解答を見ずにもう一度試そう。", 16, SUB)
    row = frame(box, pady=24)
    button(row, "今日の提案へ", app.home, INK, GREEN)
    button(row, "学習記録を見る", app.progress)
