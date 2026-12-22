import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


def home():
    return Path(os.environ.get("KIT_HOME") or Path.home() / ".kit").expanduser()


@contextmanager
def connect():
    folder = home()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / "coach.sqlite3"
    path.touch(mode=0o600, exist_ok=True)
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db
    finally:
        db.close()
