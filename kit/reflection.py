from time import monotonic
from kit.history import record


def reflect(db, q, mode):
    start = monotonic()
    helped = False
    while True:
        line = input("声に出すか手元で書き、完了したらEnter（? / :s / :q / :a 解答例）> ").strip()
        if line in (":q", ":s"):
            return line
        if line == ":a":
            print("解答例", q.answers[1], q.why)
            record(db, q, False, True, monotonic() - start, mode + "/自己評価")
            return "review"
        if line != "?":
            break
        print(q.hint)
        helped = True
    elapsed = monotonic() - start
    print(f"{elapsed:.0f}秒 ｜ 解答例 {q.answers[1]}\n確認 ｜ {q.why}")
    while True:
        rating = input("自己評価 2 説明できた / 1 部分的 / 0 再挑戦 / :q 終了 > ").strip()
        if rating == ":q":
            return rating
        if rating in ("0", "1", "2"):
            break
    ok = rating == "2"
    record(db, q, ok, helped, elapsed, mode + "/自己評価")
    return "pass" if ok and not helped else "review"
