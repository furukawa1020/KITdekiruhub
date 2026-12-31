"""Two-part problems for theory practice."""
from fractions import Fraction
from . import Step
from .pairs import Pair, topic


@topic("rank", "linear", "singular", "線形代数・階数　行の従属を崩したときの階数")
def make_rank(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"行列の第1行が [{a}, {b}]、第2行が [{a*c}, {b*c}] である。",
        Step("行列の階数は？", 1,
             f"第2行は第1行の {c} 倍。非ゼロの行が1本残る。"),
        Step("右下の成分だけを1増やすと階数は？", 2,
             f"行列式は {a}×{b*c+1}−{b}×{a*c} = {a}。0でないので独立。"),
    )


@topic("basis", "linear", "solve", "線形代数・基底　基底を入れ替えた後の座標")
def make_basis(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"平面の順序付き基底を u=(1,0), v=({c},1) とする。ベクトル w=({a+c*b},{b}) を考える。",
        Step("基底 (u,v) に関する w の第1座標は？", a,
             f"第2成分から v の係数は {b}。残りは {a+c*b}−{c}×{b}。"),
        Step("基底を (v,u) に入れ替えると第1座標は？", b,
             "先頭に来るのは元の v の係数。ベクトル自体は変わらない。"),
    )


@topic("slope", "analysis", "chain", "解析・微分　割線と接線の傾き")
def make_slope(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"f(x) = x² + {b}x とする。",
        Step(f"x = {a} と x = {a+c} の2点を結ぶ割線の傾きは？", 2*a+b+c,
             f"差分商を整理すると、2点のx座標の和に {b} を足した値。"),
        Step(f"x = {a} における接線の傾きは？", 2*a+b,
             f"導関数は 2x + {b}。x に {a} を代入する。"),
    )


@topic("area", "analysis", "integral", "解析・積分　符号付き積分と面積")
def make_area(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    return Pair(
        f"y = x と x 軸を区間 [−{a}, {b}] で考える。",
        Step("この区間での x の定積分は？", Fraction(b*b-a*a, 2),
             f"原始関数は x²/2。右側から左側を引き ({b*b}−{a*a})/2。"),
        Step("x 軸との間の面積の合計は？", Fraction(b*b+a*a, 2),
             f"負の部分を正に折り返す。三角形2つで ({b*b}+{a*a})/2。"),
    )


@topic("conditional", "prob", "sampling", "確率・独立性　復元抽出と非復元抽出の同色確率")
def make_conditional(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    return Pair(
        f"袋に赤玉 {a} 個と青玉 {b} 個があり、無作為に2回引く。",
        Step("1回目に引いた玉を戻すとき、同色になる確率は？", Fraction(a*a+b*b, (a+b)**2),
             f"赤赤と青青を足す。({a}²+{b}²)/{a+b}²。"),
        Step("戻さずに引くとき、同色になる確率は？", Fraction(a*(a-1)+b*(b-1), (a+b)*(a+b-1)),
             f"2回目には同色の玉も全体も1個減る。分子は {a}×{a-1}+{b}×{b-1}。"),
    )


@topic("test", "prob", "bayes", "確率・検査　感度と陽性的中率の分母")
def make_test(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"製品検査で不良品 {b+c} 個のうち {b} 個を陽性と判定し、良品からも {a} 個を陽性と判定した。",
        Step("不良品のうち陽性になった割合（感度）は？", Fraction(b, b+c),
             f"実際の不良品全体 {b+c} 個を分母にする。"),
        Step("陽性のうち不良品だった割合（陽性的中率）は？", Fraction(b, b+a),
             f"判定が陽性の製品は {b}+{a} 個。分母を入れ替える。"),
    )


@topic("complete", "logic", "cycles", "離散数学・グラフ　完全グラフの辺数と頂点削除後の辺数")
def make_complete(r):
    n = r.randint(2, 6)+2
    return Pair(
        f"自己ループも多重辺もない {n} 頂点の無向完全グラフを考える。",
        Step("辺の総数は？", n*(n-1)//2,
             f"端点2個の組を1回ずつ数え、{n}×{n-1}/2。"),
        Step("頂点を1個とその頂点に接続する辺を消すと、辺は何本残る？", (n-1)*(n-2)//2,
             f"残りも完全グラフ。頂点数を {n-1} に変える。"),
    )


@topic("arrange", "logic", "spacing", "離散数学・順列　順序の有無による選び方の違い")
def make_arrange(r):
    n = r.randint(2, 6)+2
    return Pair(
        f"異なる {n} 人から2人を重複なしで選ぶ。",
        Step("代表と副代表を1人ずつ決める方法は何通り？", n*(n-1),
             f"役職が異なる。代表を {n} 通り、副代表を残りの {n-1} 通りから選ぶ。"),
        Step("役職の区別をなくして委員2人を選ぶと何通り？", n*(n-1)//2,
             "2人を交換しても同じ組なので、順序付きの数を2で割る。"),
    )


@topic("speed", "systems", "pipeline", "計算機・高速化　逐次部分を残す並列化の所要時間と倍率")
def make_speed(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"1台で逐次部分が {b} 秒、並列化できる部分が {a*c} 秒かかる。並列部分だけを {c} 台に均等分割し、追加費用はない。",
        Step("並列化した全体の所要秒数は？", b+a,
             f"逐次部分は残す。{b}+{a*c}/{c}。"),
        Step("1台に比べた高速化倍率は？", Fraction(b+a*c, b+a),
             f"元の全体時間を短縮後の全体時間で割る。{b+a*c}/{b+a}。"),
    )


@topic("block", "systems", "offset", "計算機・記憶管理　ページ数と最終ページの未使用量")
def make_block(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    page = 2**(a+3)
    size = a*page+b
    return Pair(
        f"ページサイズ {page} バイトの環境で、{size} バイトをページ先頭から連続して格納する。",
        Step("最低何ページ必要？", a+1,
             f"整数除算の商は {a} だが、余り {b} バイトにも1ページ必要。"),
        Step("最終ページの未使用量は何バイト？", page-b,
             f"最後のページから使用分を引く。{page}−{b}。"),
    )


@topic("flow", "algo", "shortest", "アルゴリズム・流量　経路のボトルネックと容量追加後の最大流")
def make_flow(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    extra = b+1
    return Pair(
        f"S→A→T と S→B→T だけからなる有向網。順に容量は ({a},{a+2}) と ({c+1},{c})。",
        Step("SからTへの最大流量は？", a+c,
             f"独立な2経路の最小容量を足す。{a}+{c}。"),
        Step(f"S→A の容量だけを {extra} 増やすと最大流量は？", a+2+c,
             "今度はA→T が上限になる。B経由は変わらない。"),
    )


@topic("merge", "algo", "lis", "アルゴリズム・マージ　整列済み列の併合の最少・最多比較回数")
def make_merge(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    return Pair(
        f"互いに異なるキーからなる長さ {a} と {b} の整列済み列を併合する。先頭同士を比較して小さい方を取り、片方が空になれば残りはそのまま写す。",
        Step("キーの最少比較回数は？", min(a,b),
             "短い列が最初に尽きるとき、その要素数だけ比較する。"),
        Step("キーの最多比較回数は？", a+b-1,
             f"最後の1個以外を全て比較で取り出す場合、{a}+{b}−1 回。"),
    )


@topic("backup", "risk", "recovery", "リスク・バックアップ　障害時点と保存間隔を変えたときの損失量")
def make_backup(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    interval = a+c
    when = 2*interval+a
    return Pair(
        f"0分から {interval} 分おきに瞬時に全データを保存。毎分 {b} 件の書き込みがあり、保存すると、その時点までの全件が保護される。{when} 分時点で障害が発生した。",
        Step("最後の保存以降、失われる書き込みは何件？", a*b,
             f"直前の保存は {2*interval} 分時点。経過 {a} 分に {b} を掛ける。"),
        Step(f"保存間隔を {c} 分に変えた場合は？（同時刻なら保存後に障害）", (when%c)*b,
             f"経過時間は {when} を {c} で割った余り。そこに毎分の件数を掛ける。"),
    )


@topic("parallel", "risk", "redundancy", "リスク・冗長化　直列系と並列系の停止確率")
def make_parallel(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    return Pair(
        f"装置AとBの停止確率は {a}/10 と {b}/10。停止事象は独立とする。",
        Step("両方とも動く必要がある直列系の停止確率は？", 1-Fraction((10-a)*(10-b), 100),
             f"両方動く確率を1から引く。1−({10-a}/10)×({10-b}/10)。"),
        Step("どちらか一方が動けばよい並列系の停止確率は？", Fraction(a*b, 100),
             f"両方が停止した場合だけ止まる。({a}/10)×({b}/10)。"),
    )


@topic("decision", "risk", "loss", "リスク・意思決定　期待損失と最悪損失を最小にする対策の違い")
def make_decision(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    bad = (a+1)*b
    fixed = 2*b
    return Pair(
        f"対策1は確率 1/{a+1} で損失 {bad}、それ以外は損失0。対策2は常に損失 {fixed}。解答には対策番号を使う。",
        Step("期待損失を最小にする対策は？", 1,
             f"対策1の期待損失は {bad}/{a+1} = {b}。対策2の {fixed} より小さい。"),
        Step("最悪時の損失を最小にする対策は？", 2,
             f"最大損失は対策1が {bad}、対策2が {fixed}。最大値の小さい方を選ぶ。"),
    )


@topic("capacity", "risk", "recovery", "リスク・復旧　縮退運転中の滞留件数と復旧後の解消時間")
def make_capacity(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    arrival = a+b
    return Pair(
        f"通常は滞留0件。毎分 {arrival} 件が到着する。障害で {c} 分間だけ毎分 {b} 件の処理に落ち、その後は毎分 {arrival+b} 件を処理する。流量は連続かつ一定とする。",
        Step("縮退運転が終わる時点での滞留は何件？", a*c,
             f"毎分 {arrival}−{b} 件ずつ増え、{c} 分間で {a*c} 件。"),
        Step("復旧後も到着が続く。滞留解消まで復旧時点から何分かかる？", Fraction(a*c, b),
             f"正味の処理能力は毎分 {arrival+b}−{arrival} 件。滞留件数をこの差で割る。"),
    )
