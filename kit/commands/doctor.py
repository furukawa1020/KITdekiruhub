from pathlib import Path
import sqlite3
import sys

from kit.bank import bank
from kit.cli import command
from kit.db import connect, home
from .codebook import CASES
from .subjects import SUBJECTS


def checks():
    from kit.training.mini import Paper
    from kit.training.skills import by_skill
    from kit.training.voice import backend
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
    skills = by_skill(items.values())
    for group in Paper.groups:
        if not any(q.answers[0] != "@self" for q in skills.get(group, ())):
            raise ValueError("英語模試の教材に不足があります " + group)
    english = sum(q.subject == "english" for q in items.values())
    voice = backend() or "未検出。台本を使えます"
    return [
        f"Python {sys.version.split()[0]} ｜ SQLite {sqlite3.sqlite_version}",
        f"標準教材 {len(items)}問 ｜ 個人教材 {len(bank())-len(items)}問",
        f"実装 {len(CASES)}課題 ｜ {sum(map(len, CASES.values()))}テストケース",
        f"英語 {english}問 ｜ 聞き取り {len(skills['listen'])}問 ｜ 書き取り {len(skills['dict'])}問",
        f"音声エンジン候補　{voice}",
        f"保存先　{home().resolve()}",
    ]


def run(args):
    print(*checks(), sep="\n")
    print("動作確認 OK ｜ KIT.pyw または python -m kit で開始")


def register(group):
    command(group, "doctor", "環境・学習DB・問題データを確認", run)
