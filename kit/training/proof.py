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
        later = later_results(results, key)
        rule(box)
        summary = f"{counts['通過']} / {sum(counts.values())} 問通過" if counts else "未測定"
        label(box, f"{title}　{summary}", 19, PURPLE, True)
        if counts:
            reasons = [f"{cause} {n}" for cause, n in counts.most_common() if cause != "通過"]
            label(box, "　".join(reasons) or "すべて通過", 16, pady=8)
        if later:
            passed = sum(ok for _, _, ok in later)
            first, second, _ = later[-1]
            label(box, f"後日の初見類題　{passed}/{len(later)} 問通過　直近 {first.upper()} → {second.upper()}", 15)
    rule(box)
    from datetime import date
    for start, end, counts in weeks(results, date.today()):
        label(box, f"{start} 〜 {end}　初回表示日で集計", 16, PURPLE, True, pady=5)
        for subject, title in (("code", "実装"), ("english", "英語")):
            group = counts[subject]
            text = (f"通過 {group['通過']} / {sum(group.values())} 問　初回未提出 {group['初回未提出']} 問"
                    if group else "未測定")
            label(box, f"{title}　{text}", 16)
    rule(box)
    label(box, "離脱は初回未提出に含めます。未提出の問題を開き直しても初回の結果は変わりません。", 14, SUB)
    button(frame(box, pady=14), "学習記録へ", app.progress)


def later_results(results, subject):
    """Consume one earlier miss per group when a later new problem is scored."""
    from .skills import skill
    pending = {}
    outcomes = []
    for stamp, q, status in results:
        if q.subject != subject or status in ("時間不明", "初回未提出"):
            continue
        group = skill(q.id, q.subject)
        if group in pending and pending[group][0] < stamp:
            _, origin = pending.pop(group)
            outcomes.append((origin, q.id, status == "通過"))
        if status != "通過":
            pending[group] = (stamp, q.id)
    return outcomes


def weeks(results, today):
    """Group by first display date, including abandoned first attempts."""
    from datetime import timedelta
    for offset in (0, 7):
        end = today - timedelta(days=offset)
        start = end - timedelta(days=6)
        subset = [r for r in results if str(start) <= r[0] <= str(end)]
        yield start, end, {s: totals(subset, s) for s in ("code", "english")}
