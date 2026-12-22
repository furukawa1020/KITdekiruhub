from pathlib import Path
import sqlite3
import sys

from kit.bank import bank
from kit.cli import command
from kit.db import connect, home
from .codebook import CASES
from .subjects import SUBJECTS


def run(args):
    print("Python", sys.version.split()[0], "｜ SQLite", sqlite3.sqlite_version)
    print("保存先", home().resolve())
    if sys.version_info < (3, 11):
        raise ValueError("Python 3.11 以上を使用してください")
    with connect() as db:
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("DBの整合性を確認できません。バックアップを確認してください")
        db.execute("CREATE TEMP TABLE kit_check(n INTEGER)")
        db.execute("DROP TABLE kit_check")
    root = Path(__file__).resolve().parents[1] / "data"
    items = bank(sorted(root.glob("*.txt")))
    if set(SUBJECTS) != {q.subject for q in items.values()}:
        raise ValueError("教材に不足があります。リポジトリの kit/data を確認してください")
    for key in CASES:
        if key not in items or items[key].subject != "code":
            raise ValueError(f"実装問題 {key} が見つかりません")
    print(f"標準教材 {len(items)}問 ｜ 個人教材 {len(bank())-len(items)}問")
    print(f"実装 {len(CASES)}課題 ｜ {sum(map(len, CASES.values()))}テストケース")
    print("動作確認 OK ｜ python -m kit で開始")


def register(group):
    command(group, "doctor", "環境・学習DB・問題データを確認", run)
