"""Local test runner for the learner's own trusted Python programs. Not a sandbox."""
import subprocess
import sys
import tempfile
from pathlib import Path
from time import monotonic

from kit.bank import lookup
from kit.cli import command
from kit.db import connect
from kit.history import record
from .codebook import CASES


def execute(path, stdin, timeout=2):
    path = Path(path).resolve(strict=True)
    if path.suffix != ".py" or not path.is_file():
        raise ValueError("自分で作成した .py ファイルを指定してください")
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as stdout, \
            tempfile.TemporaryFile() as stderr:
        try:
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", str(path)], cwd=tmp,
                                  input=(stdin + "\n").encode(), stdout=stdout, stderr=stderr,
                                  timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            return False, "時間超過"
        if proc.returncode:
            stderr.seek(0)
            return False, "実行エラー " + stderr.read(800).decode(errors="replace").strip()
        stdout.seek(0)
        output = stdout.read(4097)
        actual = output.decode(errors="replace").strip()
        if len(output) > 4096:
            return False, "出力上限 4096 バイトを超えました"
        return True, actual


def mismatch(expected, actual):
    want, got = expected.splitlines(), actual.splitlines()
    for i, (left, right) in enumerate(zip(want, got), 1):
        if left != right:
            j = next((n for n, (x, y) in enumerate(zip(left, right)) if x != y),
                     min(len(left), len(right)))
            return f"{i}行目 {j+1}文字目"
    if len(want) > len(got):
        return f"{len(got)+1}行目が不足"
    if len(got) > len(want):
        return f"{len(want)+1}行目が余分"
    return "改行を確認"


def check(path, stdin, expected, timeout=2):
    success, actual = execute(path, stdin, timeout)
    if not success:
        return actual
    if actual != expected:
        return f"不一致 ｜ {mismatch(expected, actual)} ｜ 期待 {expected[:100]!r} / 実際 {actual[:100]!r}"
    return None


def judge(key, path):
    print("自作コードを端末上の権限で実行します。隔離環境ではありません。")
    for n, (stdin, expected) in enumerate(CASES[key], 1):
        error = check(path, stdin, expected)
        if error:
            print(f"ケース{n} {error}\n入力\n{stdin}")
            return False
    print(f"全{len(CASES[key])}ケース通過")
    return True


def run(args):
    start = monotonic()
    ok = judge(args.id, args.path)
    with connect() as db:
        record(db, lookup(args.id), ok, args.hint, monotonic()-start, "judge")
    return 0 if ok else 1


def register(group):
    p = command(group, "judge", "自作のPython解答のみ実行・採点（サンドボックスなし）", run)
    p.add_argument("id", choices=CASES)
    p.add_argument("path")
    p.add_argument("--hint", action="store_true", help="ヒントを使った提出")
