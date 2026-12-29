from pathlib import Path
import sqlite3
import sys

from kit.bank import bank
from kit.cli import command
from kit.db import connect, home
from .codebook import CASES
from .subjects import SUBJECTS


def training_checks():
    from kit.training.bugs import TASKS, check
    from kit.training.reading import ITEMS
    from kit.training.stress import extra
    examples = {
        "scan": ("-1", "-1"), "hash": ("2 2 2", "3"), "prefix": ("1 1 2", "2"),
        "binary": ("1 1", "0"), "dp": ("4 2 3", "3"), "heap": ("0 1 1 2", "1"),
        "window": ("abba", "2"), "paths": ("4 2 3 3 4 4 2", "0"),
        "reuse": ("6 3 1", "0"),
        "empty_prefix": ("2 -2 0", "3"),
        "nonempty": ("-7 -1", "-1"),
        "parentheses": (")(", "0"),
        "last_window": ("2 1 2 3", "5"),
        "rounding": ("4 5", "2"),
        "early": ("0 6 1 3 3 4", "2"),
        "strict": ("1 1 2", "2"),
        "discard": ("2 -3 1 2", "3"),
        "hops": ("6 1 2", "3"),
        "overlap": ("aaaa aa", "3"),
        "duplicate": ("2 1 2 2", "1"),
    }
    if set(examples) != set(TASKS) or not all(check(k, *v).solved for k, v in examples.items()):
        raise ValueError("反例教材の出力を確認してください。")
    if len({item.topic for item in ITEMS.values()}) < 3:
        raise ValueError("読解3問に必要な文章が足りません。")
    for key, item in ITEMS.items():
        if (not all(item.grade(item.answer, item.citation)) or len(set(item.choices)) != 3
                or len(item.feedback) != 3 or not all(item.feedback)):
            raise ValueError("読解の選択肢と根拠を確認してください " + key)
    for key, cases in CASES.items():
        _, batch = extra(key, seed=724, count=2)
        if len(set(dict(batch)) - set(dict(cases))) != 2 or any(not output for _, output in batch):
            raise ValueError("追加ケースを確認してください " + key)
    from kit.exam import TOPICS, question
    from kit.grading import grade
    for key in TOPICS:
        q = question(f"v-x-{key}-0")
        if not grade(q, q.answers[0]) or q.subject not in SUBJECTS:
            raise ValueError("数値演習を確認してください " + key)
    return f"院試演習 {len(TOPICS)}テーマ ｜ 反例 {len(TASKS)}問 ｜ 根拠付き読解 {len(ITEMS)}問 ｜ 追加ケース生成 {len(CASES)}課題"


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
        training_checks(),
        f"音声エンジン候補　{voice}",
        f"保存先　{home().resolve()}",
    ]


def run(args):
    print(*checks(), sep="\n")
    print("動作確認 OK ｜ KIT.pyw または python -m kit で開始")


def register(group):
    command(group, "doctor", "環境・学習DB・問題データを確認", run)
