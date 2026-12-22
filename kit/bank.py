"""One row per exercise: id, subject, level, minutes, question, answers, hint, explanation."""
import re
from dataclasses import dataclass
from pathlib import Path

from kit.commands.subjects import SUBJECTS
from kit.db import home


@dataclass(frozen=True)
class Question:
    id: str
    subject: str
    level: int
    mins: int
    prompt: str
    answers: tuple[str, ...]
    hint: str
    why: str


def read(path):
    for num, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        try:
            key, subject, level, minutes, prompt, answers, hint, why = (
                x.strip().replace(r"\n", "\n") for x in line.split("|"))
            options = tuple(x.strip() for x in answers.split("~"))
            q = Question(key, subject, int(level), int(minutes), prompt, options, hint, why)
            if (not re.fullmatch("[a-z][a-z0-9_-]{0,39}", key)
                    or key.startswith("v-") or subject not in SUBJECTS
                    or not 1 <= q.level <= 3 or not 1 <= q.mins <= 120
                    or (options[0] == "@self" and len(options) < 2)
                    or not all([prompt, *options, hint, why])):
                raise ValueError()
            yield q
        except ValueError as exc:
            raise ValueError(f"{path.name} {num}行目の問題形式を確認してください") from exc


def bank(paths=None):
    if paths is None:
        paths = sorted(Path(__file__).with_name("data").glob("*.txt"))
        custom = home() / "questions.txt"
        if custom.is_file():
            paths.append(custom)
    result = {}
    for path in paths:
        for q in read(path):
            if q.id in result:
                raise ValueError(f"問題IDが重複しています {q.id}")
            result[q.id] = q
    return result


def lookup(key):
    if key.startswith("v-"):
        from kit.variations import variant
        return variant(key)
    q = bank().get(key)
    if q is None:
        raise ValueError("問題が見つかりません。list でIDを確認してください")
    return q
