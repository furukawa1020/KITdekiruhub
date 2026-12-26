"""Store drafts locally outside the repository. Restoring never runs code."""
from kit.db import home


def path(key):
    if not key.isascii() or not key.isalnum():
        raise ValueError("不正な問題ID")
    return home() / "drafts" / (key + ".txt")


def write(key, source):
    dest = path(key)
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile("w", encoding="utf-8", dir=dest.parent, delete=False) as f:
        f.write(source)
    from pathlib import Path
    Path(f.name).replace(dest)


def read(key):
    file = path(key)
    return file.read_text(encoding="utf-8") if file.is_file() else None


def available():
    from kit.commands.codebook import CASES
    from kit.bank import bank
    items = bank()
    return [items[k] for k in sorted(CASES, key=lambda k: path(k).stat().st_mtime
            if path(k).is_file() else 0, reverse=True) if path(k).is_file()]


def show(app):
    from kit.desktop import frame, label, button, rule, INK, GREEN, SUB
    box = app.screen("実装と英語", "実装の下書き", "DRAFTS")
    label(box, "問題ごとの最新保存。提出済みも含みます。復元すると支援ありになります。", 15, SUB)
    saved = available()
    if not saved:
        label(box, "保存した下書きはありません。", 17, pady=12)

    def resume(q):
        app.single(q)
        app.editor.restore()

    for q in saved:
        rule(box)
        label(box, q.prompt.splitlines()[0], 16, bold=True)
        button(frame(box, pady=8), f"{q.id.upper()} を開く", lambda item=q: resume(item), INK, GREEN)
