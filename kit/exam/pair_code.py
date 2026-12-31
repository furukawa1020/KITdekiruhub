"""Two-part problems for code practice."""
from . import Step
from .pairs import Pair, topic


@topic("checksum", "code", "prefix", "累積和　半開区間と右端を含む区間の和")
def make_checksum(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    values = [a, b, c, a+c, b+c]
    sums = [0]
    for value in values:
        sums.append(sums[-1] + value)
    return Pair(
        f"0始まりの配列 {values}。P[k] は先頭 k 個の和。",
        Step("添字 [1, 3) の和は？", sums[3]-sums[1],
             f"P[3]−P[1] = {sums[3]}−{sums[1]}。添字3は含めない。"),
        Step("右端も含む [1, 3] の和は？", sums[4]-sums[1],
             f"添字3を含めるには、先頭4個を取る。P[4]−P[1] = {sums[4]}−{sums[1]}。"),
    )


@topic("lower", "code", "binary", "二分探索　同じ値が並ぶ列の挿入位置の左右差")
def make_lower(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    values = [1]*a + [b]*b + [b+1, b+2]
    return Pair(
        f"昇順の列 {values} に {b} を挿入する。添字は0から。",
        Step("同じ値の左端に挿入する添字は？", a,
             f"初めて {b} 以上になる位置。手前に1が {a} 個ある。"),
        Step("同じ値の右側に挿入する添字は？", a+b,
             f"初めて {b} を超える位置。等しい {b} 個も飛ばす。"),
    )


@topic("evict", "code", "stack", "キュー　追加と先頭削除を入れ替えたときの残存要素")
def make_evict(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    return Pair(
        f"空のキューで、先頭削除は空なら何もしない。最後には必ず {b} を末尾に追加する。",
        Step(f"先に {a} を追加し、先頭を削除した場合、最後の先頭要素は？", b,
             f"追加した {a} が消え、最後の {b} が残る。"),
        Step(f"削除してから {a} を追加した場合、最後の先頭要素は？", a,
             f"空での削除には効果がない。順に {a}, {b} が残る。"),
    )


@topic("window", "code", "window", "区間走査　窓幅を変えたときの最大区間和")
def make_window(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    v = [a, b, -c, b-1, c]
    two = [x+y for x, y in zip(v, v[1:])]
    three = [x+y for x, y in zip(two, v[2:])]
    return Pair(
        f"配列 {v} から連続する要素をちょうど指定個数選ぶ。",
        Step("2個選ぶ場合の最大和は？", max(two),
             f"左から窓を1つずつ動かすと {two}。"),
        Step("3個選ぶ場合の最大和は？", max(three),
             f"各窓に右隣の値を加算すると {three}。負の値も含める。"),
    )


@topic("freq", "code", "hash", "頻度表　一致する添字ペアと新しい重複の寄与")
def make_freq(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    # Separate the labels from their frequencies.
    x, y = b, b+1
    return Pair(
        f"整数 {x} が {a} 個、{y} が {c} 個の配列。異なる添字 i < j で値が等しい組を数える。",
        Step("一致する組の総数は？", a*(a-1)//2 + c*(c-1)//2,
             f"値ごとに2個を選び、{a}×{a-1}/2 + {c}×{c-1}/2。"),
        Step(f"{x} を末尾に1個追加すると何組増える？", a,
             f"新しい添字と、既存の {x} の各添字が1組ずつ増える。"),
    )


@topic("mutable", "code", "scan", "リストの参照　浅いコピーと独立したコピーの差")
def make_mutable(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    return Pair(
        f"Python で毎回 A = [[{a}], [0]] から始める。B を作った後、B[0][0] += {b} を実行する。",
        Step("B = A[:] としたときの A[0][0] は？", a+b,
             f"外側だけが複製される。先頭の内側のリストは共通なので {a}+{b}。"),
        Step("B = [row[:] for row in A] としたときの A[0][0] は？", a,
             "各行を複製したので、変更はBの中だけに残る。"),
    )


@topic("range", "code", "scan", "反復処理　正方向と逆方向でのrangeの終端")
def make_range(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    end = a+b
    forward = list(range(1, end, c))
    backward = list(range(end, 0, -a))
    return Pair(
        "Python の range で最後に生成される整数を読む。",
        Step(f"range(1, {end}, {c}) の末尾は？", forward[-1],
             f"生成される列は {forward}。終端値は含まない。"),
        Step(f"range({end}, 0, -{a}) の末尾は？", backward[-1],
             f"負の刻みでは0より大きい間だけ続く。列は {backward}。"),
    )


@topic("stack", "code", "stack", "スタック　括弧列の未対応数と必要な補完数")
def make_stack(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    text = ")"*c + "("*b + ")"*(b-a if b > a else 1)
    left = min(a, b-1)
    return Pair(
        f"括弧列 {text} を左から読む。対応する開き括弧がない閉じ括弧は読み飛ばす。",
        Step("最後にスタックに残る開き括弧はいくつ？", left,
             f"冒頭の閉じ括弧を除き、開き {b} 個から閉じ {b-left} 個を引く。"),
        Step("読み飛ばさず、挿入だけで正しい列にする最少挿入数は？", left+c,
             f"冒頭には開きが {c} 個、末尾には閉じが {left} 個必要。"),
    )


@topic("jump", "code", "dp", "動的計画法　階段の途中を通れなくした場合の経路数")
def make_jump(r):
    n = r.randint(2, 6)+2
    k = r.randint(2, n-1)
    ways = [1, 1]
    for i in range(2, n+1):
        ways.append(ways[-1]+ways[-2])
    return Pair(
        f"0段から {n} 段へ、毎回1段か2段上がる。",
        Step("全経路数は？", ways[n],
             f"直前の1段下と2段下からの経路を足す。0段から順に {ways}。"),
        Step(f"{k} 段目に着地できない場合は？", ways[n]-ways[k]*ways[n-k],
             f"禁止した段を通る {ways[k]}×{ways[n-k]} 通りを全体から引く。"),
    )


@topic("relax", "code", "paths", "重み付き経路　辺の重みを変えた後の最短距離")
def make_relax(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    direct = a+b
    via = a+b-1
    return Pair(
        f"有向辺は S→G が {direct}、S→A が {a}、A→G が {b-1} の3本だけ。",
        Step("SからGまでの最短距離は？", via,
             f"直行 {direct} と経由 {a}+{b-1} を比較する。"),
        Step(f"A→G の重みだけを {c} 増やすと最短距離は？", direct,
             f"経由は {via+c}。直行は {direct} のままなので経路が切り替わる。"),
    )


@topic("component", "code", "paths", "連結成分　二つの連結成分をつなぐ前後の到達数")
def make_component(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    return Pair(
        f"無向グラフには頂点数が {a} と {b} の連結成分だけがある。最初の成分から始める。",
        Step("開始頂点自身を除いて到達可能な頂点数は？", a-1,
             "同じ成分から開始頂点1つを除く。"),
        Step("両成分を辺1本でつないだ後に到達可能な数は？（自身を除く）", a+b-1,
             f"新たに別成分の {b} 頂点が全て到達可能になる。"),
    )


@topic("priority", "code", "heap", "優先度付きキュー　最小値を抜いてから追加した後の先頭")
def make_priority(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    values = [a+b, a, a+b+c, a+c]
    remaining = a+min(b, c)
    return Pair(
        f"空の最小ヒープに {values} を順に追加する。",
        Step("最初の取り出しで得る値は？", a,
             f"最小キー {a} が根にある。"),
        Step(f"その直後に {c} を追加した場合、次の最小値は？", min(remaining, c),
             f"残った最小値 {remaining} と、新しく加えた {c} の小さい方を採用する。"),
    )


@topic("cover", "code", "greedy", "貪欲法　終了時刻と開始時刻の一致を許す場合の最大件数")
def make_cover(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    ends = [0, a, a+b, a+b+c]
    return Pair(
        f"予定は (0,{a}), ({a},{a+b}), ({a+b},{a+b+c}), (0,{ends[-1]}) の4件。各組は開始・終了時刻。",
        Step("終了と次の開始が同時でよい場合の最大件数は？", 3,
             "終了の早い予定を選ぶと、先頭の短い3件を続けて入れられる。"),
        Step("終了と次の開始に正の間隔が必要なら最大何件？", 2,
             "中央の予定を外して最初と3番目を選ぶ。全時間の予定は他と両立しない。"),
    )


@topic("rotate", "code", "scan", "循環配列　左右の回転で先頭に来る要素")
def make_rotate(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    values = [a+i*b for i in range(5)]
    k = a % 2 + 1
    return Pair(
        f"配列 {values} の端からはみ出した要素は反対の端へ回す。毎回元の配列から始める。",
        Step(f"左に {k} 個回したとき先頭の値は？", values[k],
             f"元の0始まりの添字 {k} にあった要素が先頭に来る。"),
        Step(f"右に {k} 個回したとき先頭の値は？", values[-k],
             f"元の末尾から {k} 番目、添字 {5-k} の要素を使う。"),
    )


@topic("prefix", "code", "scan", "文字列照合　重複一致を許す場合と許さない場合の件数")
def make_prefix(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    n = a+b
    width = b+2
    return Pair(
        f"文字 a を {n} 個並べた文字列から、a が {width} 個連続する部分文字列を探す。",
        Step("重なりを許す場合、何か所で一致する？", n-width+1,
             f"開始位置は0から {n-width} まで。"),
        Step("一致したらその末尾の次から探し直すと何回一致する？", n//width,
             f"幅 {width} ずつ消費するので {n} を {width} で割った商。"),
    )


@topic("matrix", "code", "scan", "二次元配列　転置前後の指定行の合計")
def make_matrix(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    matrix = [[a, b, c], [c, a, 2], [b, c+1, a]]
    return Pair(
        f"行列 {matrix}。内側のリストが1行。上から1行目、2行目と数える。",
        Step("元の2行目の合計は？", c+a+2,
             f"2行目の3項 {c}, {a}, 2 を足す。"),
        Step("転置後の2行目の合計は？", b+a+c+1,
             f"元の2列目が並ぶため {b}+{a}+{c+1}。"),
    )
