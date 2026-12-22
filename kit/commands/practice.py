from time import monotonic

from kit.bank import lookup
from kit.cli import command
from kit.db import connect
from kit.grading import grade
from kit.history import record
from kit.reflection import reflect


def ask(db, q, mode="practice"):
    print(f"\n{q.id}  Lv{q.level}  目安{q.mins}分\n{q.prompt}")
    if q.answers[0] == "@self":
        return reflect(db, q, mode)
    start = monotonic()
    from kit.training.listening import transcript
    from kit.training.voice import speak
    helped = False
    if transcript(q):
        error = speak(transcript(q))
        if error:
            print(error, transcript(q))
            helped = True
    while True:
        answer = input("解答（? ヒント / :s 保留 / :q 終了 / :a 答えを見る）> ").strip()
        if answer in (":q", ":s"):
            return answer
        if not answer:
            continue
        if answer == "?":
            print(q.hint)
            helped = True
            continue
        ok = answer != ":a" and grade(q, answer)
        record(db, q, ok, helped, monotonic() - start, mode)
        print("正解" if ok else f"復習しよう ｜ 解答例 {q.answers[0]}")
        print(q.why)
        return "pass" if ok and not helped else "review"


def run(args):
    with connect() as db:
        for key in args.ids:
            if ask(db, lookup(key)) == ":q":
                break


def register(group):
    command(group, "practice", "IDを指定して演習", run).add_argument("ids", nargs="+")
