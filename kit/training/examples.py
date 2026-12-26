"""User-authored local regression examples, separate from scored cases."""
from kit.db import connect


def cases(db, key):
    db.execute("""CREATE TABLE IF NOT EXISTS my_cases(
        qid TEXT, stdin TEXT, expected TEXT, PRIMARY KEY(qid,stdin))""")
    return list(map(tuple, db.execute(
        "SELECT stdin,expected FROM my_cases WHERE qid=? ORDER BY rowid", (key,))))


def store(db, key, data, expected):
    saved = dict(cases(db, key))
    if not expected.strip():
        raise ValueError("期待する出力を入力してください。")
    if len(data.encode()) > 8192 or len(expected.encode()) > 4096:
        raise ValueError("入力は8192バイト、出力は4096バイトまでです。")
    if data not in saved and len(saved) >= 10:
        raise ValueError("1問につき10件までです。")
    db.execute("""INSERT INTO my_cases VALUES(?,?,?)
        ON CONFLICT(qid,stdin) DO UPDATE SET expected=excluded.expected""",
               (key, data, expected.strip()))


def remember(editor):
    with connect() as db:
        store(db, editor.q.id, editor.stdin.get("1.0", "end-1c"), editor.expected.get("1.0", "end-1c"))
        count = len(cases(db, editor.q.id))
    editor.result.config(text=f"反例を保存しました。現在 {count} 件。")
