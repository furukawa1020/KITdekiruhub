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
    list_saved(editor)
    editor.result.config(text=f"反例を保存しました。現在 {count} 件。")


def replay(source, tests):
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from kit.commands.judge import check
    failed = []
    with TemporaryDirectory() as directory:
        path = Path(directory) / "challenge.py"
        path.write_text(source, encoding="utf-8")
        for i, (data, expected) in enumerate(tests, 1):
            message = check(path, data, expected)
            if message:
                failed.append(f"反例 {i}　入力 {data[:120]!r}　{message}")
    return "\n".join([f"保存した反例　{len(tests)-len(failed)} / {len(tests)} 件通過", *failed])


def forget(editor):
    with connect() as db:
        saved = cases(db, editor.q.id)
        db.execute("DELETE FROM my_cases WHERE qid=? AND stdin=?",
                   (editor.q.id, editor.stdin.get("1.0", "end-1c")))
        removed = len(saved) - len(cases(db, editor.q.id))
    list_saved(editor)
    editor.result.config(text="この入力の反例を削除しました。" if removed else "この入力は未登録です。")


def list_saved(editor):
    """Reload a saved pair into the two fields without executing any code."""
    from kit.desktop import frame, button, label, SUB
    for child in editor.casebox.winfo_children():
        child.destroy()
    with connect() as db:
        saved = cases(db, editor.q.id)

    def load(data, expected):
        for field, value in ((editor.stdin, data), (editor.expected, expected)):
            field.delete("1.0", "end")
            field.insert("1.0", value)
        editor.stdin.focus_set()
        editor.result.config(text="入力と期待出力を読み込みました。")

    for i, (data, expected) in enumerate(saved, 1):
        row = frame(editor.casebox, pady=3)
        button(row, f"反例 {i} を開く", lambda x=data, y=expected: load(x, y))
        preview = repr(data[:48]) + ("…" if len(data) > 48 else "")
        label(row, preview, 14, SUB)
