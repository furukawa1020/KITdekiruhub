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
