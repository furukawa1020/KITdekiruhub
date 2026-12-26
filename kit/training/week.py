"""Two complete, adjacent seven-day windows, ending today."""
from dataclasses import dataclass
from datetime import timedelta

from kit.history import independent
from .metrics import measured


@dataclass
class Window:
    days: int = 0
    seconds: int = 0
    total: int = 0
    first: int = 0
    solved: int = 0


def compare(rows, day):
    result = [{key: Window() for key in ("code", "english")} for _ in range(2)]
    active = set()
    seen = set()
    last = str(day)
    split = str(day-timedelta(days=6))
    start = str(day-timedelta(days=13))
    for r in rows:
        qid, stamp = r["qid"], r["day"]
        first = qid not in seen
        seen.add(qid)
        if not start <= stamp <= last or not measured(r):
            continue
        index = int(stamp < split)
        bucket = result[index][r["subject"]]
        key = (r["subject"], stamp)
        bucket.days += key not in active
        active.add(key)
        bucket.total += 1
        if r["mode"] != "judge":
            bucket.seconds += r["seconds"]
        if first:
            bucket.first += 1
            bucket.solved += independent(r)
    return result


def show(app):
    from datetime import date
    from kit.db import connect
    from kit.history import history
    from kit.desktop import frame, button, label, rule, PURPLE, SUB
    end = date.today()
    with connect() as db:
        windows = compare(history(db), end)
    box = app.screen("学習記録", "この7日間の練習", "WEEK")
    label(box, "同じ問題の2回目以降は回数に含め、初見の成績からは外します。自己評価は対象外です。", 15, SUB)
    for i, group in enumerate(windows):
        rule(box)
        last = end-timedelta(days=i*7)
        caption = "前の7日" if i else "今日まで"
        label(box, f"{caption}　{last-timedelta(days=6)} 〜 {last}", 17, PURPLE, True)
        for key, title in (("code", "実装"), ("english", "英語")):
            v = group[key]
            rate = f"{v.solved} / {v.first} 問" if v.first else "未測定"
            minutes, seconds = divmod(v.seconds, 60)
            label(box, f"{title}　{v.days} 日　{v.total} 回　{minutes}分{seconds:02}秒　初見の自力正解 {rate}",
                  16, pady=6)
    rule(box)
    label(box, "問題の種類や難度は日によって変わります。正解率を比べるときは問題数も確認してください。", 14, SUB)
    row = frame(box, pady=14)
    button(row, "集中練習へ", app.train)
    button(row, "学習記録に戻る", app.progress)
