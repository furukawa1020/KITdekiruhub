"""Find a counterexample. All examples use fixed, bounded functions; no eval."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Bug:
    title: str
    prompt: str
    snippet: str
    why: str
    compare: Callable[[str], tuple[int, int]]
    skill: str


@dataclass(frozen=True)
class Result:
    expected: int
    actual: int
    prediction: int

    @property
    def broken(self):
        return self.expected != self.actual

    @property
    def solved(self):
        return self.broken and self.expected == self.prediction


TASKS = {}


def challenge(key, title, prompt, snippet, why, skill=None):
    def register(compare):
        TASKS[key] = Bug(title, prompt, snippet, why, compare, skill or key)
        return compare
    return register


def numbers(raw, low=1, high=12):
    fields = raw.split()
    if not low <= len(fields) <= high:
        raise ValueError(f"空白で区切った整数を {low}〜{high} 個入れてください。")
    try:
        if any(len(x) > 5 or "_" in x for x in fields):
            raise ValueError
        values = list(map(int, fields))
        if all(abs(x) <= 99 for x in values):
            return values
    except ValueError:
        pass
    raise ValueError("整数は −99〜99 で指定してください。")


def check(key, raw, prediction):
    if len(raw) > 160:
        raise ValueError("入力は160文字までです。")
    try:
        if len(prediction.strip()) > 8 or "_" in prediction:
            raise ValueError
        guess = int(prediction)
    except ValueError:
        raise ValueError("正しい出力の予想を整数で入力してください。") from None
    return Result(*TASKS[key].compare(raw.strip()), guess)


@challenge("scan", "最大値", "整数を1〜12個。配列 a の最大値を出すはずの処理です。",
           "best = 0\nfor x in a:\n    best = max(best, x)\nprint(best)",
           "すべて負なら配列にない 0 が残ります。先頭要素で初期化しましょう。")
def maximum(raw):
    a = numbers(raw)
    return max(a), max([0] + a)


@challenge("hash", "同じ値のペア", "整数を2〜12個。a[i] = a[j] かつ i < j となる組の数を出します。",
           "seen = set()\ntotal = 0\nfor x in a:\n    total += x in seen\n    seen.add(x)\nprint(total)",
           "3回目の出現は前の2個とペアになります。集合ではなく、それまでの出現回数を加算します。")
def pairs(raw):
    a = numbers(raw, 2)
    return sum(a[:i].count(x) for i, x in enumerate(a)), len(a)-len(set(a))


@challenge("prefix", "範囲の合計", "左端 l、右端 r、配列 a の順に空白で入力。1番目から数え、両端を含む合計を出します。例 1 2 0 4",
           "s = [0]\nfor x in a:\n    s.append(s[-1] + x)\nprint(s[r] - s[l])",
           "s[l] を引くと左端まで消えます。s[l-1] を引き、要素が1個の区間も確かめます。")
def interval_sum(raw):
    left, right, *a = numbers(raw, 3, 14)
    if not 1 <= left <= right <= len(a):
        raise ValueError("1 ≤ 左端 ≤ 右端 ≤ 配列の長さ にしてください。")
    return sum(a[left-1:right]), sum(a[left:right])


@challenge("binary", "しきい値", "しきい値 k、昇順の整数列 a の順に入力。k 未満の個数を出します。例 2 1 3",
           "lo, hi = 0, len(a)\nwhile lo < hi:\n    mid = (lo+hi)//2\n    if a[mid] <= k: lo = mid+1\n    else: hi = mid\nprint(lo)",
           "k と同じ値を含めています。左を進める条件を a[mid] < k に変え、同じ値が並ぶ場合も確認します。")
def threshold(raw):
    k, *a = numbers(raw, 2, 13)
    if sorted(a) != a:
        raise ValueError("しきい値以降は小さい順に並べてください。")
    return sum(x < k for x in a), sum(x <= k for x in a)


@challenge("dp", "荷物は一つだけ", "容量 W、1個だけある品物の重さ w、価値 v の順に正の整数を3つ。積める最大価値を出します。",
           "d = [0] * (W+1)\nfor j in range(w, W+1):\n    d[j] = max(d[j], d[j-w]+v)\nprint(d[W])",
           "小さい容量から更新すると同じ品物を再利用します。各品物について大きい容量から更新します。")
def knapsack(raw):
    capacity, weight, value = numbers(raw, 3, 3)
    if min(capacity, weight, value) < 1:
        raise ValueError("すべて正の整数にしてください。")
    return value if capacity >= weight else 0, capacity//weight*value


@challenge("heap", "会議室を再利用", "2件の開始・終了を順に a b c d と入力。会議は [a,b) と [c,d) で a ≤ c。必要な部屋数を出します。",
           "rooms = 1\nif c <= b:\n    rooms += 1\nprint(rooms)",
           "終了時刻 b で部屋は空きます。次の開始 c と重なるのは c < b の場合です。")
def meetings(raw):
    a, b, c, d = numbers(raw, 4, 4)
    if not (a < b and c < d and a <= c):
        raise ValueError("開始 < 終了、1件目の開始 ≤ 2件目の開始 としてください。")
    return 1 + (c < b), 1 + (c <= b)


@challenge("window", "重複しない最長部分", "英小文字1〜16字。文字が重複しない連続部分の最大長を出します。",
           "last = {}\nleft = best = 0\nfor i, x in enumerate(s):\n    if x in last: left = last[x]+1\n    last[x] = i\n    best = max(best, i-left+1)\nprint(best)",
           "窓の外にある古い出現位置で左端を戻さないよう、left = max(left, last[x]+1) とします。")
def window(raw):
    if not 1 <= len(raw) <= 16 or not all("a" <= x <= "z" for x in raw):
        raise ValueError("英小文字を1〜16字入れてください。")
    best = left = 0
    last = {}
    for i, x in enumerate(raw):
        if x in last:
            left = last[x]+1
        last[x] = i
        best = max(best, i-left+1)
    correct = max(j-i for i in range(len(raw)) for j in range(i+1, len(raw)+1)
                  if len(set(raw[i:j])) == j-i)
    return correct, best


@challenge("paths", "グラフを2色に塗る", "頂点数 n（2〜8）、以降は無向辺の両端を順に入力。頂点は1〜n、辺は1〜12本。隣同士を別の色にできれば1、無理なら0。例 3 1 2 2 3",
           "# paint は指定点から到達できる全頂点を調べる\nprint(int(paint(1)))",
           "頂点1から届かない場所に奇数長の閉路があると見落とします。未探索の頂点ごとに塗り始めます。")
def graph(raw):
    n, *ends = numbers(raw, 3, 25)
    if not 2 <= n <= 8 or len(ends) % 2 or min(ends) < 1 or max(ends) > n:
        raise ValueError("頂点数と、辺ごとの2頂点を確認してください。")
    edges = list(zip(ends[::2], ends[1::2]))
    if any(u == v for u, v in edges):
        raise ValueError("同じ頂点への辺は使えません。")
    reachable = {1}
    for _ in range(n):
        for u, v in edges:
            if u in reachable or v in reachable:
                reachable.update((u, v))

    def possible(vertices):
        return int(any(all((bits >> (u-1)) % 2 != (bits >> (v-1)) % 2
                           for u, v in edges if u in vertices and v in vertices)
                       for bits in range(1 << n)))
    return possible(range(1, n+1)), possible(reachable)


@challenge("reuse",
           "同じ要素を二度使う",
           "目標 k と整数列 a を順に入力。異なる二つの位置の和が k なら1、なければ0。整数列は1〜12個。",
           "seen = set(a)\nprint(int(any(k-x in seen for x in a)))",
           "値が k の半分のとき、自分自身と組にしてしまいます。左から一つずつ、過去の値だけを検索します。", skill="hash")
def reuse(raw):
    k,*a = numbers(raw,2,13)
    good = any(k-x in a[:i] for i,x in enumerate(a))
    return int(good), int(any(k-x in a for x in a))


@challenge("empty_prefix",
           "先頭からの和が0",
           "整数列 a を1〜12個。合計が0になる空でない連続区間の個数を答えます。",
           "seen = {}\ns = count = 0\nfor x in a:\n    s += x\n    count += seen.get(s, 0)\n    seen[s] = seen.get(s, 0) + 1\nprint(count)",
           "走査前にも累積和は0です。最初に seen = {0: 1} として、先頭から始まる区間を拾います。", skill="prefix")
def empty_prefix(raw):
    a = numbers(raw)
    good = sum(sum(a[i:j]) == 0 for i in range(len(a)) for j in range(i+1, len(a)+1))
    return good, good-sum(sum(a[:j]) == 0 for j in range(1,len(a)+1))


@challenge("nonempty",
           "空でない部分列の和",
           "整数列 a を1〜12個。空でない連続区間を一つ選んだときの最大の和を出します。",
           "best = cur = 0\nfor x in a:\n    cur = max(0, cur+x)\n    best = max(best, cur)\nprint(best)",
           "全て負でも一つ以上選ぶ条件です。先頭の値で初期化し、それ以降は前の区間を延ばすか、今の値から始めます。", skill="dp")
def nonempty(raw):
    a = numbers(raw)
    good = max(sum(a[i:j]) for i in range(len(a)) for j in range(i+1,len(a)+1))
    return good, max(good,0)


@challenge("parentheses",
           "括弧の順番",
           "半角の ( と ) だけを1〜32文字入力。正しく対応していれば1、そうでなければ0。",
           "print(int(s.count(\"(\") == s.count(\")\")))",
           "途中で閉じ括弧の個数が先行したら不正です。最後の残高と、走査中の最小残高の両方を調べます。", skill="stack")
def parentheses(raw):
    if not 1 <= len(raw) <= 32 or set(raw)-set("()"):
        raise ValueError("半角の丸括弧だけを1〜32文字入力してください。")
    balance = low = 0
    for c in raw:
        balance += 1 if c == "(" else -1
        low = min(balance, low)
    return int(low == balance == 0), int(balance == 0)


@challenge("last_window",
           "最後の窓の見落とし",
           "幅 k、整数列 a（1〜12個）の順。連続する k 個の合計の最大値を求めます。",
           "best = sum(a[:k])\nfor i in range(len(a)-k):\n    best = max(best, sum(a[i:i+k]))\nprint(best)",
           "最後の始点は len(a)−k です。range の上限を1増やし、最後の候補も調べます。", skill="window")
def last_window(raw):
    k,*a = numbers(raw, 2, 13)
    if not 1 <= k <= len(a):
        raise ValueError("窓幅は1以上、配列の長さ以下です。")
    values = [sum(a[i:i+k]) for i in range(len(a)-k+1)]
    return max(values), max(values[:-1] or values)


@challenge("rounding",
           "処理日数の端数",
           "1日の処理能力 k と、処理する量 n を順に入力。どちらも正の整数です。必要な最少日数を求めます。",
           "print(n // k)",
           "割り切れないときはもう1日必要です。(n+k-1)//k で正の整数の割り算を切り上げられます。", skill="binary")
def rounding(raw):
    k, n = numbers(raw,2,2)
    if min(k,n) < 1:
        raise ValueError("処理能力と量には正の整数を入力してください。")
    return (n+k-1)//k, n//k


@challenge("early",
           "会議を開始順に選ぶ",
           "会議の開始と終了を交互に入力（1〜6件）。前の終了と同時に次を始められます。出席できる最大件数を求めます。",
           "last = -100\ncount = 0\nfor a, b in sorted(meetings):\n    if a >= last:\n        count += 1\n        last = b\nprint(count)",
           "開始が早い長時間の会議を選ぶと、短い会議を複数逃します。終了の早い順に選びます。", skill="greedy")
def early(raw):
    fields = numbers(raw,2)
    pairs = list(zip(fields[::2],fields[1::2]))
    if len(fields)%2 or any(a>=b for a,b in pairs):
        raise ValueError("開始が終了より早い時刻の組を入れてください。")

    def attend(items):
        count, end = 0, -100
        for a,b in items:
            if a>=end:
                count, end = count+1, b
        return count
    return attend(sorted(pairs, key=lambda p:p[1])), attend(sorted(pairs))


@challenge("strict",
           "等号と増加部分列",
           "整数列 a を1〜12個。順番を変えずに選んだ値が毎回厳密に増えるとき、最大何個を選べますか？",
           "d = [1]*len(a)\nfor i in range(len(a)):\n    for j in range(i):\n        if a[j] <= a[i]:\n            d[i] = max(d[i], d[j]+1)\nprint(max(d))",
           "等しい値を連結できるのは非減少の場合だけです。厳密に増加する条件は < を使います。", skill="dp")
def strict(raw):
    a = numbers(raw)

    def length(equal):
        d = []
        for i,x in enumerate(a):
            d.append(1+max((d[j] for j,y in enumerate(a[:i]) if y<x or (equal and y==x)), default=0))
        return max(d)
    return length(False),length(True)


@challenge("discard",
           "上位K件を残す",
           "件数 k と整数列 a（1〜12個）を順に入力。大きい順に k 個の和を求めます。",
           "keep = []\nfor x in a:\n    keep.append(x)\n    if len(keep) > k:\n        keep.remove(max(keep))\nprint(sum(keep))",
           "上位の値を残すには最小値を捨てます。最小ヒープに k 件だけ保持できます。", skill="heap")
def discard(raw):
    k,*a = numbers(raw,2,13)
    if not 1 <= k <= len(a):
        raise ValueError("k は1以上、要素数以下です。")
    a.sort()
    return sum(a[-k:]), sum(a[:k])


@challenge("hops",
           "直行と経由の費用",
           "直行費用 d、経由の前半 a、後半 b を順に入力。いずれも正の整数です。最小の移動費用を出します。",
           "routes = [(1, d), (2, a+b)]\nprint(min(routes)[1])",
           "組は第1要素の辺数が優先されるため直行が常に選ばれます。辺の費用が異なるなら費用合計を比べます。", skill="paths")
def hops(raw):
    d,a,b = numbers(raw,3,3)
    if min(d,a,b)<=0:
        raise ValueError("費用は正の整数です。")
    return min(d,a+b), d


@challenge("overlap",
           "重なる一致",
           "英小文字の本文 s と検索語 t を空白で区切って入力（各1〜24文字）。重なりも含む出現回数を求めます。",
           "print(s.count(t))",
           "str.count は一致した長さだけ先に進みます。重なる一致は開始位置を一文字ずつ動かして検査します。", skill="scan")
def overlap(raw):
    fields = raw.split()
    if len(fields)!=2 or any(len(v)>24 or not v.isascii() or not v.isalpha() or not v.islower()
                            for v in fields):
        raise ValueError("英小文字の本文と検索語を空白で区切ってください。")
    s,t = fields
    return sum(s.startswith(t,i) for i in range(len(s))),s.count(t)


@challenge("duplicate",
           "最初に一致する位置",
           "検索値 k と昇順の整数列 a（1〜12個）。最初に一致する添字を0始まりで答え、なければ−1。",
           "from bisect import bisect_right\ni = bisect_right(a, k) - 1\nprint(i if i >= 0 and a[i] == k else -1)",
           "右端の直前は最後の一致です。最初の一致には bisect_left を使い、範囲内で同じ値か確認します。", skill="binary")
def duplicate(raw):
    k,*a = numbers(raw,2,13)
    if sorted(a)!=a:
        raise ValueError("検索値以降は昇順です。")
    positions = [i for i,x in enumerate(a) if x==k]
    return (positions[0],positions[-1]) if positions else (-1,-1)
