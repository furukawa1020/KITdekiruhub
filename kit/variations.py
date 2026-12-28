import re
from fractions import Fraction
from random import Random


def variant(key):
    from kit.bank import Question

    if key.startswith("v-x-"):
        from kit.exam import question
        return question(key)
    match = re.fullmatch(r"v-(linear|analysis|prob)-(0|[1-9][0-9]{0,8})", key)
    if not match:
        raise ValueError("形式は v-linear-1 など。番号は0〜999999999です")
    subject, seed = match.groups()
    rng = Random(int(seed))
    a, b, c, d = (rng.randint(1, 9) for _ in range(4))
    if subject == "linear":
        prompt = f"行列 [[{a},{b}],[{c},{d}]] の行列式は？"
        answer = a*d-b*c
        hint = "対角方向の積の差。"
        why = f"{a}×{d}−{b}×{c}={answer}"
    elif subject == "analysis":
        prompt = f"f(x)={a}x²+{b}x+{c} のとき f′({d}) は？"
        answer = 2*a*d+b
        hint = "微分すると定数項は消える。"
        why = f"f′(x)={2*a}x+{b}。代入すると {answer}。"
    else:
        prompt = f"赤{a}個、白{b}個の袋から戻さず2個引く。両方赤の確率は？"
        answer = Fraction(a*(a-1), (a+b)*(a+b-1))
        hint = "1個引いたあとの残りを数える。"
        why = f"({a}/{a+b})×({a-1}/{a+b-1})={answer}"
    return Question(key, subject, 1, 2, prompt, (str(answer),), hint, why)


def add_seen(items, rows):
    for r in rows:
        if r["qid"].startswith("v-"):
            items[r["qid"]] = variant(r["qid"])
    return items
