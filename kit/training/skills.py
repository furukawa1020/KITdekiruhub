"""Skill IDs are stable across UI revisions and do not require DB migrations."""
import re

from kit.commands.subjects import SUBJECTS


LABELS = {
    "scan": "基本走査", "hash": "ハッシュ表", "window": "窓とポインタ",
    "stack": "スタック・キュー", "dp": "動的計画法", "paths": "グラフ探索",
    "words": "文脈語彙", "grammar": "文法", "reading": "読解", "talk": "発話・作文",
}
ORIGINAL = dict(zip(("code1", "code2", "code3", "code4", "code5", "code6"),
                    ("scan", "hash", "window", "stack", "dp", "paths")))
ORIGINAL["warm2"] = "grammar"
PREFIXES = {"vocab": "words", "gram": "grammar", "read": "reading", "talk": "talk"}


PREFIXES["hash"] = "hash"
LABELS["hash"] = "ハッシュ表"

PREFIXES["prefix"] = "prefix"
LABELS["prefix"] = "累積和"

PREFIXES["pointer"] = "window"
LABELS["window"] = "窓とポインタ"

PREFIXES["binary"] = "binary"
LABELS["binary"] = "二分探索"

PREFIXES["stack"] = "stack"
LABELS["stack"] = "スタック・キュー"

PREFIXES["greedy"] = "greedy"
LABELS["greedy"] = "貪欲法"

PREFIXES["paths"] = "paths"
LABELS["paths"] = "グラフ探索"

PREFIXES["dp"] = "dp"
LABELS["dp"] = "動的計画法"

PREFIXES["heap"] = "heap"
LABELS["heap"] = "優先度付きキュー"

PREFIXES["string"] = "scan"
LABELS["scan"] = "基本走査"

PREFIXES["bug"] = "debug"
LABELS["debug"] = "バグ発見"

PREFIXES["work"] = "words"
LABELS["words"] = "文脈語彙"

PREFIXES["form"] = "form"
LABELS["form"] = "品詞"

PREFIXES["link"] = "link"
LABELS["link"] = "前置詞と接続"

PREFIXES["verb"] = "verb"
LABELS["verb"] = "主語と時制"

PREFIXES["phrase"] = "phrase"
LABELS["phrase"] = "連語"

PREFIXES["mail"] = "mail"
LABELS["mail"] = "英文メール"

PREFIXES["pair"] = "pair"
LABELS["pair"] = "複数文書の照合"

PREFIXES["make"] = "make"
LABELS["make"] = "英文の組み立て"

PREFIXES["listen"] = "listen"
LABELS["listen"] = "聞き取り"

PREFIXES["dict"] = "dict"
LABELS["dict"] = "書き取り"

def skill(key, subject):
    if key in ORIGINAL:
        return ORIGINAL[key]
    prefix = re.sub(r"\d+$", "", key)
    return PREFIXES.get(prefix, subject)


def name(key):
    return LABELS.get(key, SUBJECTS.get(key, key))


def by_skill(items):
    groups = {}
    for q in items:
        if q.subject in ("code", "english"):
            groups.setdefault(skill(q.id, q.subject), []).append(q)
    return groups
