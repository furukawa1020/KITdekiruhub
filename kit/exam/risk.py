"""Loss, recovery and redundancy in hypothetical systems."""
from fractions import Fraction as F

from . import Step, Worked, topic


@topic("loss", "risk", "誤警報と見逃しの損失", 3, "総損失", "誤警報", "見逃し")
def loss(r):
    cost, alarm = r.randint(4, 12), r.randint(1, 3)
    fn, fp = r.randint(3, 8), r.randint(5, 18)
    fewer, more = r.randint(1, fn), r.randint(3, 20)
    delta = more*alarm - fewer*cost
    return Worked(
        f"見逃し1件の損失は{cost}、誤警報1件は{alarm}。同じデータで A は見逃し{fn}件・誤警報{fp}件、"
        f"B は見逃し{fn-fewer}件・誤警報{fp+more}件です。総損失の差 B−A は？",
        delta, "件数の変化に、それぞれの損失単価を掛けます。",
        f"B は A より見逃しが {fewer} 件減り、誤警報が {more} 件増えました。",
        f"差は −{fewer}×{cost}+{more}×{alarm}={delta}。負の値なら B が低損失です。",
        ((-delta, "差の順番は B から A を引きます。"),),
        steps=(
            Step("方式 A の総損失は？", fn*cost+fp*alarm,
                 "見逃しと誤警報で別々に件数と単価を掛け、足します。"),
            Step("方式 B の総損失は？", (fn-fewer)*cost+(fp+more)*alarm,
                 "B の件数を使って同じ単価で求めます。差を取るのは最後です。"),
        ),
    )


@topic("recovery", "risk", "復旧曲線", 3, "復旧時間", "停止相当")
def recovery(r):
    a, b, c = (r.randint(1, 8) for _ in range(3))
    p = r.randint(2, 8)*10
    duration = a + F((100-p)*(2*b+c),200)
    return Worked(
        f"平常時を100％とするサービスが {a} 時間完全停止し、直後に {p}％へ回復。"
        f"その水準が {b} 時間続いた後、{c} 時間かけて直線的に100％へ復旧します。"
        "機能低下分を積分した完全停止相当の時間は？",
        duration, "時間と未復旧割合のグラフを描き、長方形と三角形に分けます。",
        f"未復旧割合は 1、{100-p}/100、最後は {100-p}/100 から0まで直線的に減ります。",
        f"{a}+({100-p}/100)×({b}+{c}/2)={duration} 時間。",
        ((a+b+c, "全復旧までの経過時間と、機能低下分の面積を区別します。"),),
        steps=(
            Step("一部回復後の水準が一定の区間だけの停止相当時間は？", F((100-p)*b, 100),
                 "平常時からの低下割合に、その水準が続いた時間を掛けます。"),
            Step("直線的に回復する区間だけの停止相当時間は？", F((100-p)*c, 200),
                 "低下割合が0まで直線的に減るので、三角形の面積です。"),
        ),
    )


@topic("redundancy", "risk", "共通原因と冗長系", 5, "共通原因", "冗長系")
def redundancy(r):
    p, c = F(r.randint(1, 5),10), F(r.randint(1, 8),100)
    conditional = 3*p*p*(1-p)+p**3
    answer = c+(1-c)*conditional
    return Worked(
        f"3台中2台以上が動けば稼働する系です。確率 {c} で共通障害が全台を停止させます。"
        f"それがない場合に各台は独立に確率 {p} で停止します。系の停止確率は？",
        answer, "共通障害がない場合、ちょうど2台と3台が止まる確率を足します。",
        f"個別停止確率を p とすると、共通障害なしでの停止確率は 3p²(1−p)+p³={conditional}。",
        f"共通障害の有無で分け、{c}+(1−{c})×{conditional}={answer}。",
        ((conditional, "共通障害がある場合も合算します。"),
         (c+conditional, "個別停止の項には共通障害が起きなかった確率を掛けます。")),
        steps=(
            Step("共通障害がないとき、ちょうど2台が停止する条件付き確率は？", 3*p*p*(1-p),
                 "稼働する1台の選び方は3通りです。独立な各台の確率を掛けます。"),
            Step("共通障害がないとき、全3台が停止する条件付き確率は？", p**3,
                 "独立な停止確率を3回掛けます。共通障害は後で合成します。"),
        ),
    )
