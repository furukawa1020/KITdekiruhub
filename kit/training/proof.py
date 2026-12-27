"""Strict first-display observations for the desktop coach."""
from .metrics import measured


def verdict(q, row, confidence):
    if not measured(row):
        return None
    if not row["ok"]:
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
