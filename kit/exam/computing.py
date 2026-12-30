"""Trace code and data structures on small, hand-checkable examples."""
from fractions import Fraction as F

from . import Step, Worked, topic


@topic("calls", "trace", "再帰の呼び出し回数", 3, "再帰の回数", "再帰木")
def calls(r):
    n = r.randint(4, 12)
    counts = [1, 1]
    for _ in range(2, n+1):
        counts.append(1+counts[-1]+counts[-2])
    return Worked(
        f"def f(n):\n    if n < 2: return n\n    return f(n-1) + f(n-2)\n\nf({n}) の計算で f は最初の呼び出しも含めて何回呼ばれますか？ メモ化はしません。",
        counts[-1], "戻り値と呼び出し回数を区別します。再帰木の各頂点が1回です。",
        "C(0)=C(1)=1、C(n)=1+C(n−1)+C(n−2)。先頭の1は自分自身です。",
        f"n=0 から順に {counts}。最後の {counts[-1]} 回が答えです。",
        ((counts[-1]-1, "最初の呼び出しも1回です。"),),
        steps=(
            Step("最初の左の再帰呼び出しから始まる部分木の呼び出し数は？", counts[-2],
                 "引数を1減らした木です。基底の回数は各1、それ以外は自分と左右の合計です。"),
            Step("右の再帰呼び出しから始まる部分木の呼び出し数は？", counts[-3],
                 "元の引数から2を引き、その呼び出し自身を含めます。"),
        ),
    )


@topic("loops", "trace", "二重ループ", 3, "ループ回数", "入れ子")
def loops(r):
    n, step = r.randint(6, 15), r.randint(2, 5)
    parts = [(i+step-1)//step for i in range(1, n+1)]
    return Worked(
        f"s = 0\nfor i in range(1, {n+1}):\n    for j in range(0, i, {step}):\n        s += 1\n\n最後の s は？",
        sum(parts), "外側を1回進めるたび、内側で数える j の個数を書き出します。",
        f"j は0から始まり i 未満なので、各回の個数は i/{step} を切り上げた値です。",
        f"各回の増分は {parts}。合計は {sum(parts)}。",
        ((sum(i//step for i in range(1, n+1)), "i が刻みの倍数でないときにも、最後の端数分で1回実行します。"),),
        steps=(
            Step("外側のループを何回実行する？", n,
                 "1から始め、range の終端を含めません。"),
            Step("外側の最後の周で内側を何回実行する？", parts[-1],
                 "最後の i を刻み幅で割って切り上げます。0から始まります。"),
        ),
    )


@topic("alias", "trace", "リストの参照", 3, "浅いコピー", "参照共有")
def alias(r):
    a, b, c, d = (r.randint(1, 9) for _ in range(4))
    return Worked(
        f"a = [[{a}], [{b}]]\nb = a\nc = a.copy()\nb[0][0] += {c}\nc[1] = [{d}]\nprint(c[0][0] + a[1][0])\n\nPython の出力は？",
        a+c+b, "外側のリストと内側のリストを分けて図にします。",
        "a と b は同じ外側リストです。c は外側だけ別で、コピー直後の内側は共有します。",
        f"c[0][0] は {a}+{c} に変わります。c[1] の差し替えでは a[1][0] は {b} のまま。答えは {a+c+b}。",
        ((a+b, "浅いコピーの内側は共有されているため、先頭の値も更新されます。"),
         (a+c+d, "外側の要素の差し替えが及ぶのは c だけです。")),
        steps=(
            Step("表示直前の c[0][0] は？", a+c,
                 "浅いコピーで先頭の内側リストは共有されます。"),
            Step("表示直前の a[1][0] は？", b,
                 "c の外側の要素を差し替えても a の参照先は変わりません。"),
        ),
    )


@topic("shortest", "algo", "最短経路", 3, "最短距離", "ダイクストラ")
def shortest(r):
    a, b, c, d, e, f = (r.randint(1, 12) for _ in range(6))
    costs = [a+d, b+e, a+c+e, f]
    return Worked(
        f"有向辺と重みは S→A {a}、S→B {b}、A→B {c}、A→T {d}、B→T {e}、S→T {f} のみ。S から T の最短距離は？",
        min(costs), "B に到達する方法を二通り比べます。",
        f"B への距離は min({b}, {a}+{c})。T には A、B または S から入ります。",
        f"SAT、SBT、SABT、ST の順に経路長は {costs} です。最短は {min(costs)}。",
        ((f, "直接の辺より、中継を経る経路が短くなることもあります。"),),
        steps=(
            Step("S から B への最短距離は？", min(b, a+c),
                 "直接進む費用と A 経由の費用を比較します。"),
            Step("B を経由して S から T に行く最小費用は？", min(b, a+c)+e,
                 "B までの最小費用に B→T の重みを加えます。"),
        ),
    )


def lengths(values, allow_equal=False):
    dp = []
    for i, value in enumerate(values):
        best = max((dp[j] for j in range(i) if values[j] < value
                    or allow_equal and values[j] == value), default=0)
        dp.append(best+1)
    return dp


@topic("lis", "algo", "最長増加部分列", 4, "lis", "増加部分列")
def lis(r):
    values = [r.randint(1, 8) for _ in range(7)]
    values.insert(r.randrange(8), r.choice(values))
    dp = lengths(values)
    return Worked(
        f"数列 {values} の最長の狭義単調増加部分列の長さは？ 順序を保ち、途中の要素は飛ばせます。",
        max(dp), "その位置で終わる増加部分列の最大長を並べます。",
        "d[i] は、それより前で値が小さい位置の d の最大値に1を足した値です。候補がなければ1です。",
        f"d={dp} となり、全体の最大値は {max(dp)} です。",
        ((max(lengths(values, True)), "同じ値は続けて採用できません。比較を < に限定します。"),),
        steps=(
            Step("先頭4要素に限ったとき、最長の長さは？", max(dp[:4]),
                 "各位置で終わる部分列の最大長を求め、先頭4位置で最大を取ります。"),
            Step("元の列の最後の要素を必ず使うとき、最長の長さは？", dp[-1],
                 "末尾より小さい値で終わる長さの最大に1を加えます。候補なしなら1です。"),
        ),
    )


@topic("intervals", "algo", "重み付き区間選択", 4, "区間選択", "区間スケジューリング")
def intervals(r):
    a, b, c, d, e = (r.randint(1, 12) for _ in range(5))
    scores = [0, a, max(a,b), max(a+c,b), max(b+d,a+d,a+c)]
    scores.append(max(scores[-1], scores[3]+e))
    return Worked(
        f"予定 (開始,終了,報酬) は (0,2,{a}), (1,3,{b}), (2,4,{c}), (3,6,{d}), (4,7,{e})。"
        "終了と開始が同時なら両方選べます。重ならない予定の最大合計報酬は？",
        scores[-1], "終了順に、その予定を入れる場合と入れない場合を比べます。",
        "先頭 i 件の最大報酬を D[i] とすると、D[i]=max(D[i−1], 報酬+D[両立する最後の位置])。",
        f"D[0] から順に {scores}。最終値は {scores[-1]} です。",
        ((a+c+e, "最多件数の組合せと最大報酬の組合せが一致するか確認しましょう。"),),
        steps=(
            Step("終了の早い3件だけを考えた最大報酬は？", scores[3],
                 "中央の1件か、両端の2件かを比較します。"),
            Step("最後の予定を必ず選ぶときの最大報酬は？", scores[3]+e,
                 "最後の開始時刻までに終了する予定を組み合わせます。"),
        ),
    )


@topic("cache", "systems", "直接マップキャッシュ", 3, "キャッシュ", "直接マップ")
def cache(r):
    size = r.choice((2, 4))
    blocks = [r.randrange(size*3) for _ in range(9)]
    slots = [None]*size
    marks = []
    for block in blocks:
        index = block % size
        marks.append("H" if slots[index] == block else "M")
        slots[index] = block
    return Worked(
        f"初期状態が空の {size} ライン直接マップキャッシュで、ブロック番号 {blocks} を順に読みます。ミスは何回？",
        marks.count("M"), "各ラインが現在持っているブロック番号を記録します。",
        f"ブロック番号を {size} で割った余りが格納先です。別のブロックが入っていたら置き換えます。",
        f"順に {' '.join(marks)}。M がミス、H がヒットなのでミスは {marks.count('M')} 回です。",
        ((len(set(blocks)), "一度読んだブロックも、同じラインの競合で追い出されることがあります。"),),
        steps=(
            Step("先頭ブロックの格納先は何番？（0始まり）", blocks[0] % size,
                 "ブロック番号をライン数で割った余りです。"),
            Step("先頭4回の読み込みのミス数は？", marks[:4].count("M"),
                 "同じラインに別のブロックが来たら、上書きしてミスを数えます。"),
        ),
    )


@topic("lru", "systems", "LRUのページ置換", 4, "lru", "ページフォルト")
def lru(r):
    size = r.randint(2, 4)
    pages = list(range(size)) + [0, size, 0] + [r.randrange(size+2) for _ in range(5)]
    recent, marks = [], []
    for page in pages:
        if page in recent:
            recent.remove(page)
            marks.append("H")
        else:
            if len(recent) == size:
                recent.pop(0)
            marks.append("F")
        recent.append(page)
    return Worked(
        f"空の {size} 枠で LRU を使います。ページ参照列 {pages} で、初回の読み込みを含むページフォルトは何回？",
        marks.count("F"), "最も古い参照を左端に置き、ヒット時にも順番を更新します。",
        f"最初の {size} ページの直後に 0 を再参照するため、次に追い出されるのは 1 です。",
        f"参照順に {' '.join(marks)}。F がフォルト、H がヒットで、合計 {marks.count('F')} 回です。",
        ((marks.count("F")-size, "空き枠への初回読み込みもフォルトに含めます。"),),
        steps=(
            Step("枠が埋まった後、最初に追い出されるページ番号は？", 1,
                 "ページ0の再参照で利用順が更新されます。最後の使用が最も古いページを探します。"),
            Step("その追い出しの直後の次の参照はヒットなら1、ミスなら0。", int(marks[size+2] == "H"),
                 "直前の置換後のページ集合に次の参照先があるか確認します。"),
        ),
    )


@topic("fcfs", "systems", "先着順の待ち時間", 4, "fcfs", "平均待ち時間")
def fcfs(r):
    arrivals = [0, r.randint(1, 4), r.randint(5, 9), r.randint(10, 15)]
    bursts = [r.randint(1, 7) for _ in arrivals]
    end, waits = 0, []
    for arrival, burst in zip(arrivals, bursts):
        start = max(end, arrival)
        waits.append(start-arrival)
        end = start+burst
    return Worked(
        f"CPU 1台で先着順に中断なしで実行します。到着時刻は {arrivals}、処理時間は対応順に {bursts}。切替時間0での平均待ち時間は？",
        F(sum(waits),4), "直前の終了より遅く到着した場合、CPU は到着時刻まで空きます。",
        "開始時刻=max(到着時刻, 直前の終了時刻)。待ち時間=開始時刻−到着時刻。",
        f"待ち時間は順に {waits}。合計を4で割って {F(sum(waits),4)}。",
        ((F(sum(waits)+sum(bursts),4), "到着から終了までの時間には処理時間も含まれます。開始までを数えます。"),),
        steps=(
            Step("2番目の処理が実際に始まる時刻は？", arrivals[1]+waits[1],
                 "1番目の終了時刻と2番目の到着の遅い方です。"),
            Step("3番目の処理の待ち時間は？", waits[2],
                 "2番目の終了から3番目の到着を引き、負なら0です。"),
        ),
    )
