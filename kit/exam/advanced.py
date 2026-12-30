"""Additional worked problems. All answers use exact arithmetic."""
from fractions import Fraction as F
from math import comb, factorial

from . import Step, Worked, topic


@topic("singular", "linear", "行列式が0になる条件", 3, "特異行列")
def singular(r):
    a, b, c = r.sample(range(2, 12), 3)
    x = F(b*c, a)
    return Worked(
        f"行列 [[{a},{b}],[{c},x]] が逆行列を持たないときの x は？",
        x, "逆行列がないとき、二つの行は比例します。",
        f"行列式は {a}x−{b}×{c}。これが0になるようにします。",
        f"対角方向の積を等しくすると {a}x={b*c} から x={x}。",
        ((b*c, "右上と左下を掛けた後、左上の係数でも割ります。"),
         (F(a*b, c), "左上と右下を掛け合わせた積が、もう一方の対角の積に等しくなります。")),
        steps=(
            Step("行列式を x の一次式にしたとき x の係数は？", a,
                 "左上と右下を掛けた項に x が含まれます。"),
            Step("同じ式の定数項は符号込みでいくつ？", -b*c,
                 "右上と左下の積を引くため、負の符号が付きます。"),
        ),
    )


@topic("orthogonal", "linear", "グラム・シュミット法", 4, "直交化")
def orthogonal(r):
    a, b, c, d = r.sample(range(1, 10), 4)
    if a*d == b*c:
        d += 1
    scale = F(a*c+b*d, a*a+b*b)
    return Worked(
        f"u=({a},{b})、v=({c},{d})。v から u 方向の成分を除いたベクトルの x 座標は？ 長さは正規化しません。",
        c-a*scale, "v から、u に平行な部分だけを引きます。",
        f"u に掛ける係数は (u・v)/(u・u)={a*c+b*d}/{a*a+b*b}。",
        f"求めるのは v−{scale}u の第1成分なので {c}−{a}×({scale})={c-a*scale}。",
        ((a*scale, "求めるのは取り除いた成分ではなく、残った成分です。"),),
        steps=(
            Step("v の u 方向への射影を t u としたとき t は？", scale,
                 "u と v の内積を u 自身の内積で割ります。"),
            Step("v の第1成分から差し引く量は？", a*scale,
                 "射影係数と u の第1成分を掛けます。"),
        ),
    )


@topic("fit", "linear", "最小二乗直線", 4, "最小二乗法")
def fit(r):
    y = r.sample(range(1, 13), 3)
    dot = y[0]+2*y[1]+3*y[2]
    return Worked(
        f"観測点 (1,{y[0]}), (2,{y[1]}), (3,{y[2]}) に直線 y=ax を当てはめます。縦方向の残差平方和が最小になる a は？",
        F(dot, 14), "各点の予測値と実測値の差を二乗し、足し合わせます。",
        f"Σ(y−ax)² を a で微分し、0と置くと aΣx²=Σxy={dot}。",
        f"Σx²=1+4+9=14。二次の係数は正なので a={F(dot,14)} で最小です。",
        ((F(sum(y), 6), "縦座標の合計と横座標の合計の比ではなく、Σxy を Σx² で割ります。"),),
        steps=(
            Step("すべての x 座標の二乗の和は？", sum(x*x for x in (1, 2, 3)),
                 "各点の第1成分を二乗してから足します。"),
            Step("各点の x と y の積を足すといくつ？", dot,
                 "同じ観測点の座標どうしを掛けて合計します。"),
        ),
    )


@topic("chain", "analysis", "連鎖律", 3, "合成関数")
def chain(r):
    a,b,k,x = (r.randint(2,5) for _ in range(4))
    u = a*x+b
    outer = k*u**(k-1)
    return Worked(
        f"f(t)=({a}t+{b})^{k} の t={x} における微分係数は？",
        a*outer, "括弧を一つの変数とみなして微分し、その中身も微分します。",
        f"u={a}t+{b} と置くと df/du={k}u^{k-1}、du/dt={a}。",
        f"u={u} を代入し df/dt=(df/du)(du/dt)={outer}×{a}={a*outer}。",
        ((outer, "内側の一次式の微分を掛けましょう。"),),
        steps=(
            Step("括弧の内側に指定の t を代入すると？", u,
                 "一次式の値だけを求め、まだべき乗しません。"),
            Step("内側を u とおく。外側だけを u で微分してその値を代入すると？", outer,
                 "指数を前に出し、べきの指数を1減らします。内側の微分は最後に掛けます。"),
        ),
    )


@topic("triangle", "analysis", "三角形の二重積分", 5, "重積分")
def triangle(r):
    a,b,h = (r.randint(2,9) for _ in range(3))
    value = F((a+b)*h**3, 6)
    return Worked(
        f"x≥0、y≥0、x+y≤{h} の領域で {a}x+{b}y を面積積分した値は？",
        value, "x を固定すると、y の上限は斜辺で決まります。",
        f"y を0から {h}−x まで動かすと {a}x({h}−x)+{b}({h}−x)²/2。",
        f"x を0から {h} まで積分すると両項の寄与は各係数に {h}³/6 を掛けたもの。和は {value}。",
        ((3*value, "領域は正方形の半分です。y の上限は x によって変わります。"),),
        steps=(
            Step("積分領域の面積は？", F(h*h, 2),
                 "二つの軸との交点から底辺と高さを求めます。"),
            Step("三角形の重心で被積分関数の値はいくつ？", F((a+b)*h, 3),
                 "各座標は三頂点の座標の平均です。一次式に代入します。"),
        ),
    )


@topic("taylor", "analysis", "テイラー係数", 3, "マクローリン")
def taylor(r):
    a, n = r.randint(2, 9), r.randint(2, 7)
    ans = F(a**n, factorial(n))
    return Worked(
        f"exp({a}x) を原点のまわりでテイラー展開したとき、x^{n} の係数は？",
        ans, "指数関数は微分するごとに内側の係数が掛かります。",
        f"原点での {n} 階導関数は {a}^{n}={a**n}。",
        f"係数は導関数の値を {n}! で割るので {a**n}/{factorial(n)}={ans}。",
        ((a**n, "導関数そのものを答えず、次数の階乗で割ります。"),),
        steps=(
            Step("求める次数と同じ回数だけ微分し、原点で評価すると？", a**n,
                 "微分するたびに指数内の x の係数を掛けます。原点で exp は1です。"),
            Step("係数を得るために微分値を割る数は？", factorial(n),
                 "指定次数までの正の整数をすべて掛けます。"),
        ),
    )


@topic("waiting", "prob", "幾何分布の期待値", 3, "幾何分布")
def waiting(r):
    b = r.randint(4, 20)
    a = r.randrange(1, b)
    p = F(a,b)
    return Worked(
        f"成功確率 {p} の独立試行を繰り返します。初めて成功した回も含めた試行回数の期待値は？",
        1/p, "最初の試行が失敗したら、また同じ状況から始まります。",
        f"期待値を E とすると E=1+({1-p})E。",
        f"({p})E=1 より E={1/p} 回。",
        ((1/p-1, "成功する前の失敗回数に、最後の成功の1回を足します。"),),
        steps=(
            Step("1回の試行で失敗する確率は？", 1-p,
                 "成功と失敗の確率の合計は1です。"),
            Step("最初に成功するまでの失敗回数の期待値は？", (1-p)/p,
                 "失敗確率を成功確率で割ります。成功した1回はまだ含めません。"),
        ),
    )


@topic("stationary", "prob", "定常確率", 4, "マルコフ連鎖")
def stationary(r):
    a,b = r.sample(range(1,10),2)
    return Worked(
        f"毎回 A から B に移る確率は {a}/10、B から A は {b}/10、他はそのままです。定常状態で A にいる確率は？",
        F(b,a+b), "定常状態では、A を出る確率と入る確率が等しくなります。",
        f"A の割合を p として {a}p={b}(1−p)。",
        f"両辺を整理すると {a+b}p={b} なので p={F(b,a+b)}。",
        ((F(a,a+b), "それは B の確率です。A に入る向きの遷移確率を分子にします。"),),
        steps=(
            Step("現在 A として、次も A にいる確率は？", F(10-a, 10),
                 "A から B に移る確率の補数を取ります。"),
            Step("定常状態の確率の比 P(A) / P(B) は？", F(b, a),
                 "A から B と B から A の流れを等しく置き、両辺を割ります。"),
        ),
    )


@topic("unbiased", "prob", "不偏分散", 4, "標本分散")
def unbiased(r):
    xs = r.sample(range(1,16), r.randint(3,5))
    n = len(xs)
    mean = F(sum(xs),n)
    ss = sum((x-mean)**2 for x in xs)
    return Worked(
        f"独立同分布の標本 {xs} から、母平均未知の場合の不偏分散を求めてください。",
        ss/(n-1), "平均との差の二乗を合計し、自由度で割ります。",
        f"標本平均は {mean}。平均との差の二乗和は {ss}。",
        f"平均の推定に自由度を一つ使うので、{n-1} で割り {ss/(n-1)}。",
        ((ss/n, "標本の大きさを n とすると、不偏分散の分母は n−1 です。"),),
        steps=(
            Step("標本平均は？", mean,
                 "各観測値の合計を標本数で割ります。"),
            Step("平均との差の二乗の和は？", ss,
                 "各観測値の二乗の和から、標本数と平均の二乗の積を引く方法もあります。"),
        ),
    )


@topic("spacing", "logic", "隣り合わない選択", 4, "隣接禁止")
def spacing(r):
    n = r.randint(7,16)
    k = r.randint(2,min(5,(n+1)//2))
    ans = comb(n-k+1,k)
    return Worked(
        f"横一列の {n} 席から {k} 席を選びます。どの二席も隣り合わない選び方は何通り？ 人の区別はしません。",
        ans, "選んだ席を左から順に詰め、必須の空席だけ取り除きます。",
        f"左から i 番目の席番号から i−1 を引くと、{n-k+1} 席から自由に選ぶ問題になります。",
        f"逆にずらせば元に戻るので C({n-k+1},{k})={ans}。",
        ((comb(n,k), "選んだ席の間には少なくとも一つ空きが必要です。"),),
        steps=(
            Step("選ぶ席の間に最低限必要な空席の合計は？", k-1,
                 "選んだ席の間だけに1席ずつ確保します。両端は不要です。"),
            Step("その空席をいったん除くと何席から選べる？", n-k+1,
                 "総座席数から最低限必要な空席を引きます。"),
        ),
    )


@topic("cycles", "logic", "完全二部グラフの四角形", 3, "完全二部グラフ")
def cycles(r):
    a,b = r.randint(2,10),r.randint(2,10)
    ways = comb(a,2)*comb(b,2)
    return Worked(
        f"左右の頂点数が {a} と {b} の完全二部グラフに、長さ4の単純閉路は何個？ 始点と向きの違いは数えません。",
        ways, "閉路上では左右の頂点が交互に現れます。",
        f"左から2頂点を選ぶ方法は {comb(a,2)} 通り。右は {comb(b,2)} 通り。",
        f"この4頂点で閉路が一つ定まるので、積は {ways}。",
        ((ways*8, "同じ閉路に始点4通りと向き2通りがあります。重複を取り除きます。"),),
        steps=(
            Step("閉路に使う左側の2頂点の選び方は？", comb(a, 2),
                 "左側から異なる2点を順序なしで選びます。"),
            Step("右側の2頂点の選び方は？", comb(b, 2),
                 "右側でも同じく順序を無視します。各頂点対の組で閉路は一つです。"),
        ),
    )


@topic("bounded", "logic", "上限付き非負整数解", 4, "仕切り法")
def bounded(r):
    n = r.randint(5,18)
    cap = r.randint(1,n-1)
    total = comb(n+2,2)
    bad = comb(n-cap+1,2)
    return Worked(
        f"x+y+z={n} を満たす非負整数の順序付き組で、x≤{cap} となるものは何個？",
        total-bad, "上限を無視した総数から、上限を超えるものを引きます。",
        f"仕切りを2本入れると全体は C({n+2},2)={total}。違反する組では x から {cap+1} を引けます。",
        f"違反数は C({n-cap+1},2)={bad}。よって {total}−{bad}={total-bad}。",
        ((total, "x が上限を超える場合を差し引きます。"),),
        steps=(
            Step("x の上限を外したとき、非負整数解は何組？", total,
                 "和に2を足し、その個数の位置から仕切り2個の場所を選びます。"),
            Step("上限を破る解は何組？", bad,
                 "x から上限に1を足した数を引き、残りの和で仕切りを数え直します。"),
        ),
    )


@topic("unwind", "trace", "再帰からの戻り値", 3, "再帰の戻り")
def unwind(r):
    n, a, b = r.randint(3,6), r.randint(2,4), r.randint(1,7)
    xs = [b]
    for i in range(1,n+1):
        xs.append(a*xs[-1]+i)
    return Worked(
        f"f(0)={b}、正の整数 i では f(i)={a}×f(i−1)+i。f({n}) の戻り値は？",
        xs[-1], "一番深い呼び出しから順に値を埋めます。",
        f"f(1)={a}×{b}+1={xs[1]}。その後も直前の値に倍率を掛けて添字を足します。",
        f"f(0) から順に {' → '.join(map(str,xs))}。最後の値が答えです。",
        ((xs[-1]-n, "外側の呼び出しで最後の添字も足します。"),),
        steps=(
            Step("f(1) は？", xs[1],
                 "初期値に倍率を掛け、引数の1を足します。"),
            Step("f(2) は？", xs[2],
                 "今求めた f(1) を使い、今度は2を加算します。"),
        ),
    )


@topic("queue", "trace", "循環キューの添字", 3, "リングバッファ")
def queue(r):
    n = r.randint(5,15)
    start = r.randrange(2,n)
    count = r.randint(n-start,n-1)
    removed = r.randint(1,count)
    return Worked(
        f"容量 {n} の空の循環キューで、次の書き込み位置は {start}。{count} 個入れてから {removed} 個取り出します。次の書き込み位置は？ 添字は0始まりで取り出し時に末尾は動きません。",
        (start+count)%n, "読み出し位置と書き込み位置は別々に動きます。",
        f"挿入で末尾が {count} 回進み、容量の位置で0に戻ります。",
        f"({start}+{count}) mod {n}={(start+count)%n}。取り出しは先頭にだけ影響します。",
        (((start+count-removed)%n, "取り出した数を末尾から引く必要はありません。"),),
        steps=(
            Step("折り返しを無視して挿入後の末尾の位置を計算すると？", start+count,
                 "開始位置に追加した個数だけを足します。まだ余りは取りません。"),
            Step("取り出し後に残る要素数は？", count-removed,
                 "挿入数から取り出した数を引きます。末尾と要素数は別に管理します。"),
        ),
    )


@topic("slice", "trace", "逆向きのスライス", 3, "負のステップ")
def slice(r):
    a = r.sample(range(1,21),9)
    left, step = r.randrange(3), r.randint(2,3)
    right = left + step*r.randint(1,2)
    idx = list(range(right,left,-step))
    s = sum(a[right:left:-step])
    return Worked(
        f"Python で a={a} のとき sum(a[{right}:{left}:-{step}]) の値は？",
        s, "負の刻み幅なので大きい添字から小さい添字へ進みます。",
        f"最初の添字は {right}。{step} ずつ減らし、{left} は含めません。",
        f"対象の添字は {idx}。対応する値を足して {s}。",
        ((s+a[left], "スライスの終了位置は、逆順でも含みません。"),),
        steps=(
            Step("スライスで取り出す要素は何個？", len(idx),
                 "開始位置から負の刻みで進みます。終了位置は含めません。"),
            Step("最後に選ばれる添字は？", idx[-1],
                 "開始位置から刻みの絶対値に取得数から1を引いた値を掛けた量を引きます。"),
        ),
    )


@topic("spanning", "algo", "最小全域木", 4, "クラスカル法")
def spanning(r):
    a,b,c,d,e = sorted(r.sample(range(1,16),5))
    return Worked(
        f"無向グラフの辺と費用は AB={b}, AC={c}, BC={a}, BD={e}, CD={d} のみです。最小全域木の費用は？",
        a+b+d, "軽い順に、別の連結成分どうしを結ぶ辺を採用します。",
        f"BC と AB を選ぶと A,B,C がつながります。AC の費用 {c} は小さくても閉路になります。",
        f"D には軽い方の CD を使い、費用は {a}+{b}+{d}={a+b+d}。",
        ((a+b+c, "三角形だけでは頂点 D が取り残されます。"),),
        steps=(
            Step("費用の小さい順に選ぶと最初の辺の費用は？", a,
                 "全辺の中で最小の費用を探します。"),
            Step("A、B、C だけをすべてつなぐ最小費用は？", a+b,
                 "三角形の中で軽い方から2辺を取り、閉路を避けます。"),
        ),
    )


@topic("coins", "algo", "最少硬貨枚数", 4, "硬貨問題")
def coins(r):
    a = r.randint(3,10)
    b = a+1
    total = a*r.randint(2,a)
    costs = [0]+[total+1]*total
    for x in range(1,total+1):
        costs[x] = min((costs[x-v]+1 for v in (a,b) if v<=x), default=total+1)
    return Worked(
        f"{a} 円と {b} 円の硬貨を何枚でも使えます。ちょうど {total} 円を払う最少枚数は？",
        costs[-1], "大きい硬貨だけで余りが出たら、その余りを作れるか確かめます。",
        f"金額 x を作る最少枚数を D(x) とし、D(0)=0、D(x)=1+min(D(x−{a}),D(x−{b}))。不可能な状態は∞です。",
        f"大きい硬貨を {total//b} 枚使うと余りは {total%b} 円。小さい硬貨だけで作れ、最少枚数は {costs[-1]} 枚です。",
        ((total//b, "端数を捨てると必要な金額に足りません。"),),
        steps=(
            Step("大きい硬貨の額から得られる枚数の下限は？", (total+b-1)//b,
                 "目標金額を大きい硬貨の額で割り、端数を切り上げます。"),
            Step("その枚数で払える最大の金額は？", ((total+b-1)//b)*b,
                 "下限枚数のすべてを大きい硬貨にします。ちょうど払えるかは別途調べます。"),
        ),
    )


@topic("lcs", "algo", "最長共通部分列", 5, "LCS")
def lcs(r):
    a,b = ("".join(r.choices("ABCD",k=6)) for _ in range(2))
    row = [0]*(len(b)+1)
    for i,x in enumerate(a, 1):
        prev,row = row,[0]
        for j,y in enumerate(b,1):
            row.append(prev[j-1]+1 if x==y else max(prev[j],row[-1]))
        if i == 3:
            prefix = row[3]
    return Worked(
        f"文字列 {a} と {b} の最長共通部分列の長さは？ 順序を保てば途中の文字を飛ばせます。",
        row[-1], "両文字列の先頭から何文字ずつ使うかで表を作ります。",
        "末尾が一致すれば左上の値に1を足し、不一致なら上と左の大きい方を取ります。",
        f"空文字列の列を含めて表の最終行は {row}。右端の {row[-1]} が答えです。",
        ((len(a), "文字を並べ替えることはできません。両方で順序を保ちます。"),),
        steps=(
            Step("両方の先頭3文字だけで、最長共通部分列の長さは？", prefix,
                 "先頭3文字の順序を保って、連続しない一致も探します。"),
            Step("両方の最後の1文字を除いたときの長さは？", prev[-2],
                 "先頭5文字ずつの表を埋めます。同じ文字なら左上に1を足し、違えば上と左の大きい方です。"),
        ),
    )


@topic("offset", "systems", "ページ内オフセット", 3, "仮想アドレス")
def offset(r):
    size = 2**r.randint(7,12)
    page,off = r.randint(2,12),r.randrange(16,size)
    addr = page*size+off
    return Worked(
        f"ページサイズは {size} バイト。仮想アドレス {addr} のページ内オフセットは何バイト？ アドレスは十進表記です。",
        off, "何ページ分を通り過ぎたかと、その余りを分けます。",
        f"{addr}={page}×{size}+{off}。",
        f"商 {page} はページ番号で、先頭からの変位は余りの {off} バイト。",
        ((page, "商はページ番号です。変位には割り算の余りを使います。"),),
        steps=(
            Step("仮想ページ番号は？（0始まり）", page,
                 "アドレスをページサイズで割った整数の商を求めます。"),
            Step("このページの先頭番地は？", page*size,
                 "ページ番号をページサイズ倍します。"),
        ),
    )


@topic("pipeline", "systems", "パイプラインの所要時間", 3, "パイプライン")
def pipeline(r):
    stages,n,stalls = r.randint(3,7), r.randint(5,22),r.randint(1,6)
    ans = stages+n-1+stalls
    return Worked(
        f"{stages} 段の空のパイプラインで {n} 命令を実行。各段1サイクルで毎サイクル1命令投入でき、全体で {stalls} サイクル停止します。最後の命令完了までのサイクル数は？",
        ans, "最初の命令が出るまでと、残りの命令が出る間に分けます。",
        f"停止がなければ最初に {stages}、以降は {n-1} サイクル。",
        f"停止を一度だけ加え、{stages}+{n-1}+{stalls}={ans} サイクル。",
        ((ans+1, "後続の命令数から最初の1命令を除きます。"),),
        steps=(
            Step("停止がなければ最初の1命令は何サイクルで完了する？", stages,
                 "各段の所要時間を合計します。"),
            Step("停止がない場合にすべての命令が完了する時刻は何サイクル後？", stages+n-1,
                 "最初の命令が完了した後、残りは1サイクルごとに完了します。"),
        ),
    )


@topic("signed", "systems", "二の補数の読み取り", 3, "補数表現")
def signed(r):
    bits = r.randint(5,9)
    raw = r.randrange(1<<(bits-1),1<<bits)
    value = raw-(1<<bits)
    return Worked(
        f"ビット列 {raw:b} を、その桁数のまま二の補数で表された符号付き整数として読むと十進数でいくつ？",
        value, "最上位ビットが立つと負の値を表します。",
        f"符号なしの値は {raw}。{bits} ビットなので 2^{bits} を引きます。",
        f"{raw}−{1<<bits}={value}。反転して1を足すと絶対値も確認できます。",
        ((raw, "符号なしとして解釈しています。最上位の重みは負です。"),),
        steps=(
            Step("このビット列を符号なし整数として読むと？", raw,
                 "右端から1、2、4と重みを付けて、1の位置を足します。"),
            Step("負数に変換する際に符号なしの値から引く数は？", 1 << bits,
                 "2をビット幅だけべき乗します。符号ビットも幅に含めます。"),
        ),
    )


@topic("availability", "risk", "稼働と修復の可用性", 3, "可用性")
def availability(r):
    up,down = r.randint(15,120),r.randint(1,14)
    ratio = F(up,up+down)
    return Worked(
        f"{up} 時間稼働してから {down} 時間修復する周期を繰り返す設備があります。長期の可用性を割合で答えてください。",
        ratio, "稼働できる時間が周期全体に占める割合です。",
        f"一周期は稼働と停止の合計なので {up}+{down}={up+down} 時間。",
        f"可用性は {up}/{up+down}={ratio}。停止時間を分子に取ると非稼働率です。",
        ((1-ratio, "分子は停止時間ではなく、利用できる時間です。"),),
        steps=(
            Step("一周期は何時間？", up+down,
                 "稼働時間に修復時間を足します。"),
            Step("一周期のうち停止している割合は？", F(down, up+down),
                 "修復時間を一周期全体で割ります。"),
        ),
    )


@topic("net", "risk", "対策の純削減額", 4, "対策費")
def net(r):
    high, low = sorted(r.sample(range(1,30),2), reverse=True)
    cost, damage = r.randint(1,80), r.randint(3,15)*100
    gross = (high-low)*damage//100
    return Worked(
        f"年に高々一度の障害で {damage} 万円の損失が出ます。年間発生確率を {high}％から {low}％に下げる対策に年 {cost} 万円かかります。費用込みの期待損失の年間削減額は何万円？ 増加なら負の値で答えます。",
        gross-cost, "対策前の期待額から、対策後の期待額と毎年の費用を引きます。",
        f"発生確率の差は {high-low} ポイント。障害による損失の減少は {damage}×{high-low}/100={gross} 万円。",
        f"対策費を引くと {gross}−{cost}={gross-cost} 万円。負ならこの仮定では費用が削減分を上回ります。",
        ((gross, "対策費は障害が発生しない年にも掛かります。"),),
        steps=(
            Step("対策前の年間期待損失は何万円？", F(high*damage, 100),
                 "発生確率を割合に直して障害1件の損失に掛けます。"),
            Step("対策費を含めた対策後の年間期待費用は何万円？", cost+F(low*damage, 100),
                 "下がった確率での期待損失に、毎年かかる対策費を足します。"),
        ),
    )


@topic("failover", "risk", "予備系への切替時間", 3, "並行復旧")
def failover(r):
    detect, switch, repair = r.randint(1,8), r.randint(3,20), r.randint(3,26)
    ans = detect+min(switch,repair)
    return Worked(
        f"停止から {detect} 分後に障害を検知。その時点から予備系への切替（{switch} 分）と主系修復（{repair} 分）を同時に始めます。どちらかが完了すると利用可能です。停止は合計何分？",
        ans, "検知の後は二つの作業が並行します。先に終わるのはどちらでしょうか。",
        f"切替完了は停止から {detect+switch} 分後、修復完了は {detect+repair} 分後。",
        f"最初に利用可能になるのは min({detect+switch}, {detect+repair})={ans} 分後です。",
        ((detect+switch+repair, "検知後の二作業を直列に足さず、早い方を選びます。"),),
        steps=(
            Step("予備系だけなら停止から何分後に使える？", detect+switch,
                 "停止から検知までの時間に切替時間を加えます。"),
            Step("主系だけなら停止から何分後に使える？", detect+repair,
                 "検知までの時間に修復時間を加えます。切替と修復は同時に始まります。"),
        ),
    )
