"""Strict first-display observations for the desktop coach."""
from .metrics import measured


def verdict(q, row, confidence):
    if not measured(row):
        return None
    if not row["ok"]:
        if row["mode"].startswith("blind/") and row["seconds"] > q.mins * 60:
            return "時間超過"
        if row["mode"] == "exam/code" and row["seconds"] > 900:
            return "時間超過"
        return "誤答"
    if row["helped"]:
        return "支援あり"
    if confidence == "勘":
        return "勘で正解"
    if row["mode"] in ("judge", "challenge") or row["seconds"] <= 0:
        return "時間不明"
    seconds = 900 if row["mode"] == "exam/code" else q.mins * 60
    return "時間超過" if row["seconds"] > seconds else "通過"


def observations(db):
    """One entry for each previously unanswered, objectively graded GUI item."""
    from kit.bank import bank
    from kit.history import history
    from .confidence import ratings
    from .exposure import displays
    from .select import objective
    items = bank()
    answers = {r["id"]: r for r in history(db)}
    values = ratings(db)
    results = []
    for key, view in displays(db).items():
        q = items.get(key)
        if not q or view["previously_answered"] or not objective(q):
            continue
        attempt = view["first_attempt"]
        row = answers.get(attempt)
        if not row:
            status = "初回未提出"
        else:
            status = verdict(q, row, values.get(attempt))
            if not status:
                continue
        results.append((view["opened"], q, status))
    return sorted(results, key=lambda x: x[0])


def totals(results, subject):
    from collections import Counter
    return Counter(status for day, q, status in results if q.subject == subject)


def show(app):
    from kit.db import connect
    from kit.desktop import frame, button, label, rule, SUB, PURPLE
    box = app.screen("学習記録", "初めて開いたときの結果", "FIRST LOOK")
    with connect() as db:
        results = observations(db)
    label(box, "画面で初めて開いた自動採点問題が対象。時間内・支援なし・勘以外の正解が通過です。", 15, SUB)
    for key, title in (("code", "実装"), ("english", "英語")):
        counts = totals(results, key)
        rule(box)
        summary = f"{counts['通過']} / {sum(counts.values())} 問通過" if counts else "未測定"
        label(box, f"{title}　{summary}", 19, PURPLE, True)
        if counts:
            reasons = [f"{cause} {n}" for cause, n in counts.most_common() if cause != "通過"]
            label(box, "　".join(reasons) or "すべて通過", 16, pady=8)
    rule(box)
    label(box, "離脱は初回未提出に含めます。未提出の問題を開き直しても初回の結果は変わりません。", 14, SUB)
    button(frame(box, pady=14), "学習記録へ", app.progress)
