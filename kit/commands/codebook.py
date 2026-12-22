from kit.tasks import collect
from kit.training.oracle import expand
from kit.bank import lookup
from kit.cli import command

EXAMPLES = collect({
    "code1": [("2 3 -4 8", "6"), ("1", "0"), ("-4 -6 -1", "-10"), ("0 0", "0")],
    "code2": [("swiss", "w"), ("abba", "-1"), ("z", "z"), ("aabbqj", "q")],
    "code3": [("2\n2 -5 6 3", "9"), ("1\n-8 -6 -9", "-6"), ("3\n1 1 1", "3"),
              ("2\n9 -1 2 3", "8")],
    "code4": [("([])", "YES"), ("([)]", "NO"), ("]", "NO"), ("", "YES"),
              ("[](", "NO"), ("()[]", "YES")],
    "code5": [("8", "2"), ("0", "0"), ("7", "2"), ("17", "4"), ("24", "4")],
    "code6": [("3 2\n1 2\n2 3", "2"), ("1 0", "0"), ("3 1\n1 2", "-1"),
              ("4 4\n2 1\n2 3\n3 4\n4 1", "1")],
})
CASES = expand(EXAMPLES)


def statement(key, hint=0):
    q = lookup(key)
    stdin, expected = CASES[key][0]
    print(f"{q.id} ｜ {q.mins}分\n{q.prompt}\n入力例\n{stdin}\n出力例\n{expected}")
    if hint:
        print(q.hint)
    if hint == 2:
        print(q.answers[1], q.why)


def register(group):
    p = command(group, "code", "標準入出力の実装課題と段階別ヒント",
                lambda a: statement(a.id, a.hint))
    p.add_argument("id", choices=CASES)
    p.add_argument("--hint", choices=(1, 2), type=int, default=0)
