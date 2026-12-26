def ratings(db):
    db.execute("""CREATE TABLE IF NOT EXISTS confidence(
        attempt INTEGER PRIMARY KEY REFERENCES attempts(id), value TEXT NOT NULL)""")
    return dict(db.execute("SELECT attempt, value FROM confidence"))


def save(db, attempt, value):
    if value:
        if value not in ("自信あり", "迷った", "勘"):
            raise ValueError("確信度が不正です")
        ratings(db)
        db.execute("INSERT INTO confidence VALUES(?, ?)", (attempt, value))


def advice(value, ok):
    if value == "自信あり" and not ok:
        return "予想と違った点を一つ言葉にしてから、別の条件でも確かめよう。"
    if value == "勘" and ok:
        return "当たった理由を説明できるか、ヒントを閉じてもう一度。"
    if value and not ok:
        return "迷った選択肢や境界条件を手元に一つ残そう。"
    return ""


def calibration(db, rows):
    from kit.history import independent
    from .metrics import measured
    values = ratings(db)
    summary = {}
    for level in ("自信あり", "迷った", "勘"):
        group = [r for r in rows if measured(r) and values.get(r["id"]) == level]
        if group:
            summary[level] = (sum(map(independent, group)), len(group))
    return summary
