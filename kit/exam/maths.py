"""Linear algebra, analysis, probability and discrete mathematics."""
from fractions import Fraction as F
from math import comb, lcm

from . import Step, Worked, topic


@topic("project", "linear", "直交射影", 4, "正射影", "射影")
def projection(r):
    a, b, x, y = (r.randint(1, 7) for _ in range(4))
    dot, norm = a*x+b*y, a*a+b*b
    length = x*x+y*y
    square = length - F(dot**2, norm)
    return Worked(
        f"点 p=({x},{y}) から、原点を通り u=({a},{b}) を方向ベクトルとする直線までの距離の二乗は？",
        square, "p を直線方向と直交方向に分けます。",
        f"p・u={dot}、u・u={norm}。射影は (p・u)/(u・u) 倍の u です。",
        f"直交成分の長さの二乗は ‖p‖²−(p・u)²/(u・u)={length}−{dot}²/{norm}={square}。",
        ((F(dot**2, norm), "求めるのは直線に垂直な成分です。射影の長さの二乗を元の長さの二乗から引きます。"),),
        steps=(
            Step("p と u の内積は？", dot,
                 "対応する成分の積を足します。"),
            Step("u の長さの二乗は？", norm,
                 "u と u の内積です。平方根は取りません。"),
        ),
    )


@topic("solve", "linear", "連立方程式", 3, "逆行列", "消去法")
def solve(r):
    a, b, c, d, u, v = (r.randint(1, 8) for _ in range(6))
    if a*d == b*c:
        d += 1
    det, numerator = a*d-b*c, d*u-b*v
    return Worked(
        f"{a}x + {b}y = {u}、{c}x + {d}y = {v} を満たす x は？",
        F(numerator, det), "y の係数をそろえ、2本の式を引きます。",
        f"第1式×{d} − 第2式×{b} より ({a}×{d}−{b}×{c})x = {d}×{u}−{b}×{v}。",
        f"行列式は {det} で非零。逆行列の第1行を右辺に掛けても x={F(numerator, det)}。",
        ((numerator, "y を消去した後、x の係数で割ったか確認してください。"),),
        steps=(
            Step("係数行列の行列式は？", det,
                 "主対角の積から反対角の積を引きます。"),
            Step("第1列を右辺に置き換えた行列の行列式は？", numerator,
                 "右辺の上の値に右下の係数を掛け、右上の係数と右辺の下の値の積を引きます。"),
        ),
    )


@topic("power", "linear", "固有値と行列のべき", 4, "固有値", "対角化")
def power(r):
    a, b, n = r.randint(2, 6), r.randint(1, 5), r.randint(2, 5)
    plus, minus = (a+b)**n, (a-b)**n
    return Worked(
        f"A=[[{a},{b}],[{b},{a}]] とする。A の {n} 乗の第1行第2列の値は？",
        (plus-minus)//2, "固有ベクトル (1,1) と (1,−1) を使って第2列を求めます。",
        f"(0,1)=((1,1)−(1,−1))/2。対応する固有値は順に {a+b} と {a-b}。",
        f"各方向を固有値の {n} 乗倍すると、第1成分は ({plus}−({minus}))/2={(plus-minus)//2}。",
        (((plus+minus)//2, "対角成分と非対角成分では、二つの固有値のべきの間の符号が違います。"),),
        steps=(
            Step("方向 (1,1) の固有値は？", a+b,
                 "A を掛けて第1成分を見ると、行の和になります。"),
            Step("方向 (1,−1) の固有値は？", a-b,
                 "対角成分から非対角成分を引きます。負号も保ちます。"),
        ),
    )


@topic("integral", "analysis", "置換積分", 4, "定積分")
def integral(r):
    a, b, n = r.randint(1, 5), r.randint(1, 4), r.randint(1, 3)
    high = b*b+a
    diff = high**(n+1)-a**(n+1)
    return Worked(
        f"関数 x(x²+{a})^{n} を x=0 から x={b} まで積分した値は？",
        F(diff, 2*(n+1)), "括弧の中を新しい変数に置き換えます。",
        f"t=x²+{a} とすると x dx=dt/2。区間は {a} から {high} に変わります。",
        f"原始関数 t^{n+1}/{2*(n+1)} に両端を代入して {F(diff,2*(n+1))}。",
        ((F(diff, n+1), "置換のとき dt=2x dx なので、係数 1/2 が必要です。"),),
        steps=(
            Step("u を括弧内の x²＋定数とすると、積分の下端の u は？", a,
                 "下端の x をそのまま u の式に代入します。"),
            Step("同じ置換で上端の u は？", high,
                 "元の上端を二乗してから定数を加えます。"),
        ),
    )


@topic("minimum", "analysis", "二変数の極小", 5, "極小点", "ヘッセ", "停留点")
def minimum(r):
    a, b, c, d = (r.randint(2, 8) for _ in range(4))
    x = F(b*c-d, a*b-1)
    return Worked(
        f"f(x,y)={a}x²+2xy+{b}y²−{2*c}x−{2*d}y の最小点での x 座標は？",
        x, "二つの偏微分が同時に0となる点を探します。",
        f"勾配を0にして2で割ると {a}x+y={c}、x+{b}y={d}。",
        f"y を消去して x={x}。ヘッセ行列の左上は {2*a}>0、行列式は {4*(a*b-1)}>0 なので正定値です。",
        ((F(c, a), "交差項 2xy の x 微分は 2y です。連立して解きます。"),),
        steps=(
            Step("偏微分を0とし2で割る。第1式に y² の係数を掛けて第2式を引いたとき、x の係数は？", a*b-1,
                 "元の二つの二次項の係数を掛け、交差項由来の1を引きます。"),
            Step("同じ消去をした式で定数だけを右辺に移すといくつ？", b*c-d,
                 "第1式の右辺に y² の係数を掛け、第2式の右辺を引きます。"),
        ),
    )


@topic("series", "analysis", "べき級数の和", 3, "無限和", "等比級数")
def series(r):
    b = r.randint(3, 12)
    a = r.randint(1, b-1)
    x = F(a, b)
    return Worked(
        f"n=1 から無限大までの n×({x})^n の総和は？",
        x/(1-x)**2, "等比級数の和を変数で微分して n を係数にします。",
        "−1<t<1 で 1+t+t²+…=1/(1−t)。項別微分すると Σ n t^(n−1)=1/(1−t)²。",
        f"両辺に t を掛けて t={x} を代入すると t/(1−t)²={x/(1-x)**2}。",
        ((1/(1-x)**2, "微分後に指数が1つ下がります。元の指数に戻すために変数を掛けます。"),),
        steps=(
            Step("公比を r とすると 1−r は？", 1-x,
                 "共通の分母にそろえて引きます。"),
            Step("r＋r²＋r³＋… の和は？", x/(1-x),
                 "初項を 1−r で割ります。元の級数とは係数が違います。"),
        ),
    )


@topic("bayes", "prob", "ベイズの定理", 4, "事後確率", "ベイズ")
def bayes(r):
    p, sensitivity, fp = r.randint(1, 15), r.randint(7, 10)*10, r.randint(1, 12)
    tp, false = p*sensitivity, (100-p)*fp
    return Worked(
        f"機器の異常率は{p}％。異常時の警報率は{sensitivity}％、正常時の警報率は{fp}％。警報時に異常である確率を0〜1で答えてください。",
        F(tp, tp+false), "1万件の内訳で、警報が出る二つの場合を数えます。",
        f"異常で警報は {p}×{sensitivity} 件、正常で警報は {100-p}×{fp} 件に相当します。",
        f"警報全体が分母なので {tp}/({tp}+{false})={F(tp,tp+false)}。",
        ((F(sensitivity, 100), "異常時の警報率と警報時の異常率では、条件が逆になります。"),),
        steps=(
            Step("異常があり、かつ警報が鳴る確率は？（0〜1）", F(tp, 10000),
                 "異常の確率と異常時の警報率をそれぞれ割合に直して掛けます。"),
            Step("正常で、かつ警報が鳴る確率は？（0〜1）", F(false, 10000),
                 "正常の確率は異常の確率の補数です。正常時の警報率を掛けます。"),
        ),
    )


@topic("sampling", "prob", "非復元抽出", 3, "超幾何", "復元しない")
def sampling(r):
    a, b, n = r.randint(4, 9), r.randint(4, 9), r.randint(2, 4)
    k = r.randint(1, n-1)
    ways = comb(a, k)*comb(b, n-k)
    total = comb(a+b, n)
    return Worked(
        f"赤{a}個、白{b}個から一様に{n}個を戻さずに引きます。赤がちょうど{k}個の確率は？",
        F(ways, total), "引いた順番を区別せず、組合せを使います。",
        f"分母は C({a+b},{n})。分子は C({a},{k})×C({b},{n-k})。",
        f"条件を満たす {ways} 通りを全 {total} 通りで割って {F(ways,total)}。",
        ((F(comb(a,k), total), "赤の選び方に、残りの白を選ぶ通り数も掛けます。"),),
        steps=(
            Step("玉を区別して順序を無視すると、すべての選び方は何通り？", total,
                 "赤と白を合計した個数から、引く個数だけ選びます。"),
            Step("赤の個数が指定どおりになる選び方は何通り？", ways,
                 "赤の選び方と残りの白の選び方を掛けます。"),
        ),
    )


@topic("variance", "prob", "共分散と分散", 3, "共分散", "一次結合")
def variance(r):
    a, b = r.randint(2, 6), r.randint(2, 6)
    cov, c = r.choice([-2, -1, 1, 2]), r.randint(1, 5)
    base = a*a + c*c*b*b
    return Worked(
        f"Var(X)={a*a}、Var(Y)={b*b}、Cov(X,Y)={cov} のとき Var(X−{c}Y) は？",
        base-2*c*cov, "中心化した一次結合を二乗して期待値を取ります。",
        f"Var(X)+{c}² Var(Y)−{2*c} Cov(X,Y) を求めます。",
        f"分散だけの和 {base} に交差項 {(-2*c*cov):+d} を加え、{base-2*c*cov}。",
        ((base, "共分散が0でないため交差項が残ります。"),),
        steps=(
            Step("Y の項だけの分散は？", c*c*b*b,
                 "定数倍の分散では係数を二乗します。"),
            Step("展開したときの共分散の項は符号込みでいくつ？", -2*c*cov,
                 "X の係数、Y の負の係数、共分散を掛けて2倍します。"),
        ),
    )


@topic("multiples", "logic", "包除原理", 3, "最小公倍数", "包除")
def multiples(r):
    a, b = r.sample(range(2, 10), 2)
    n = r.randint(80, 180)
    total, both = n//a+n//b, n//lcm(a,b)
    return Worked(
        f"1〜{n} の整数で、{a} の倍数と {b} の倍数のうち片方だけを満たすものは何個？",
        total-2*both, "共通部分が合計で何回数えられたかを調べます。",
        f"両方の倍数は {lcm(a,b)} の倍数で {both} 個。",
        f"片方だけなので重複した数を2回分引き、{n//a}+{n//b}−2×{both}={total-2*both}。",
        ((total-both, "和集合には両方の倍数も1回ずつ含まれます。もう1回分を除きます。"),),
        steps=(
            Step("両方の倍数になる最小の正の整数は？", lcm(a, b),
                 "重なる周期は二つの数の最小公倍数です。"),
            Step("範囲内に両方の倍数は何個？", both,
                 "上限を重なる周期で割って切り捨てます。"),
        ),
    )


@topic("onto", "logic", "全射の個数", 4, "全射")
def onto(r):
    n = r.randint(3, 10)
    base = 3**n-3*2**n
    return Worked(
        f"{n} 個の要素を持つ集合から3個の要素を持つ集合への全射はいくつ？",
        base+3, "値を一つも取らない行き先がある写像を除きます。",
        f"全写像は3^{n} 通りです。特定の行き先を使わない写像は2^{n} 通りです。",
        f"定数写像3通りを二重に引くので補正し、3^{n}−3×2^{n}+3={base+3}。",
        ((base, "二つの行き先を使わない定数写像を二重に引いています。"),),
        steps=(
            Step("全射という制約を外すと写像は何通り？", 3**n,
                 "定義域の各要素から独立に3通りの行き先を選びます。"),
            Step("値域の特定の1要素を使わない写像は何通り？", 2**n,
                 "使わない要素は固定済みです。残る2通りから各行き先を選びます。"),
        ),
    )


@topic("leaves", "logic", "木の葉の数", 3, "握手補題", "次数分布")
def leaves(r):
    a, b, c = (r.randint(1, 8) for _ in range(3))
    return Worked(
        f"ある無向木の次数2、3、4の頂点は順に {a}、{b}、{c} 個で、残りは全て葉です。葉の個数は？",
        2+b+2*c, "木の辺数は頂点数より1少なく、次数和は辺数の2倍です。",
        f"葉を L 個とすると L+{2*a+3*b+4*c}=2(L+{a+b+c}−1)。",
        f"整理すると L=2+{b}+2×{c}={2+b+2*c}。次数2の頂点数には依存しません。",
        ((b+2*c, "木の辺数を頂点数−1として式を立て直しましょう。"),),
        steps=(
            Step("葉以外の頂点は全部でいくつ？", a+b+c,
                 "次数2以上の頂点の個数を合計します。"),
            Step("葉以外の頂点の次数の和は？", 2*a+3*b+4*c,
                 "次数ごとに個数を掛けて足します。"),
        ),
    )
