"""Skill IDs are stable across UI revisions and do not require DB migrations."""
import re

from kit.commands.subjects import SUBJECTS


LABELS = {
    "scan": "基本走査",
    "hash": "ハッシュ表",
    "window": "窓とポインタ",
    "stack": "スタック・キュー",
    "dp": "動的計画法",
    "paths": "グラフ探索",
    "words": "文脈語彙",
    "grammar": "文法",
    "reading": "読解",
    "abstract": "研究要旨",
    "scope": "主張の範囲",
    "compare": "数値と比較",
    "condition": "条件と例外",
    "refer": "指示語",
    "action": "連絡と推論",
    "prepverb": "動詞と前置詞",
    "talk": "発話・作文",
    "prefix": "累積和",
    "binary": "二分探索",
    "greedy": "貪欲法",
    "heap": "優先度付きキュー",
    "debug": "バグ発見",
    "form": "品詞",
    "link": "前置詞と接続",
    "verb": "主語と時制",
    "phrase": "連語",
    "mail": "英文メール",
    "pair": "複数文書の照合",
    "make": "英文の組み立て",
    "listen": "聞き取り",
    "dict": "書き取り",
}
ORIGINAL = dict(zip(("code1", "code2", "code3", "code4", "code5", "code6"),
                    ("scan", "hash", "window", "stack", "dp", "paths")))
ORIGINAL["warm2"] = "grammar"
PREFIXES = {
    "vocab": "words",
    "gram": "grammar",
    "read": "reading",
    "abstract": "abstract",
    "scope": "scope",
    "compare": "compare",
    "condition": "condition",
    "refer": "refer",
    "action": "action",
    "changed": "listen",
    "dictneg": "dict",
    "prepverb": "prepverb",
    "researchtalk": "talk",
    "talk": "talk",
    "hash": "hash",
    "prefix": "prefix",
    "pointer": "window",
    "binary": "binary",
    "stack": "stack",
    "greedy": "greedy",
    "paths": "paths",
    "dp": "dp",
    "heap": "heap",
    "string": "scan",
    "bug": "debug",
    "work": "words",
    "form": "form",
    "link": "link",
    "verb": "verb",
    "phrase": "phrase",
    "mail": "mail",
    "pair": "pair",
    "make": "make",
    "listen": "listen",
    "dict": "dict",
}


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
