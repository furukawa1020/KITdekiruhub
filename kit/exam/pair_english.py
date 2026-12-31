"""Two-part problems for english practice."""
from fractions import Fraction
from . import Step
from .pairs import Pair, topic


@topic("retained", "english", "abstract", "研究英語・脱落　募集人数と追跡調査の有効人数")
def make_retained(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"We screened {10*b} volunteers. Of these, {a} were ineligible. We enrolled everyone else. At follow-up, {c} enrolled participants did not respond.",
        Step("How many were enrolled?", 10*b-a,
             f"screened は候補全員を指す。登録者は {10*b}−{a} 人。"),
        Step("How many provided follow-up data?", 10*b-a-c,
             f"did not respond の {c} 人は登録済み。登録者からだけ引く。"),
    )


@topic("relative", "english", "compare", "研究英語・変化率　相対的な改善率とポイント差")
def make_relative(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    base = 10*a
    gain = b+3
    return Pair(
        f"The proportion of correct answers rose from {base}% to {base+gain}%.",
        Step("What was the increase in percentage points?", gain,
             f"percentage points は割合の差。{base+gain}−{base}。"),
        Step("What was the relative increase, in percent?", Fraction(100*gain, base),
             f"relative なら元の割合で割る。{gain}÷{base}×100。"),
    )


@topic("deadline", "english", "condition", "英文要項・締切　暦日と平日で数える締切の違い")
def make_deadline(r):
    n = r.randint(2, 6)+3
    return Pair(
        "The office issued the notice on Monday the 1st. Count from the following day. Business days exclude weekends only. Deadlines never roll over.",
        Step(f"What day of the month is {n} calendar days later?", n+1,
             f"calendar days は土日を含む。1日に {n} を足す。"),
        Step(f"What day of the month is {n} business days later?", n+3,
             "火〜金で4営業日。週末の2日を飛ばし、次の月曜から残りを数える。"),
    )


@topic("median", "english", "reading", "研究英語・代表値　外れ値を残した平均値と中央値")
def make_median(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    outlier = a+5*b+5
    values = [a-2, a-1, a, a+3, outlier]
    return Pair(
        f"The observed delays were {values} ms. Retain every observation, including the outlier.",
        Step("What is the arithmetic mean in ms?", Fraction(sum(values), 5),
             f"retain は外れ値も残す指示。合計 {sum(values)} を5で割る。"),
        Step("What is the median in ms?", a,
             "median は小さい順で中央の値。5件では第3の値になる。"),
    )


@topic("baseline", "english", "abstract", "英文要旨・比較　基準手法と前処理を除いた場合の差")
def make_baseline(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    base = 60+a
    return Pair(
        f"The full model scored {base+b}, outperforming the baseline by {b} points. Removing preprocessing from the full model cost {c} points.",
        Step("By how many points did the full model beat the baseline?", b,
             f"outperforming ... by は比較対象との差。ベースラインは {base}。"),
        Step("What is the score without preprocessing minus the baseline score? Use a negative value if lower.", b-c,
             f"除去で失った {c} 点を元の差 {b} 点から引く。負なら基準未満。"),
    )


@topic("balance", "english", "reading", "研究英語・標本　均等割付と除外後の少ない群の人数")
def make_balance(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    size = 5*b
    x, y = max(a,c), min(a,c)-1
    return Pair(
        f"We assigned {2*size} people equally to two arms. We then excluded {x} from the intervention arm and {y} from the control arm.",
        Step("How many people were initially in each arm?", size,
             "equally to two arms なので初めは総数を2で割る。"),
        Step("How many remained in the smaller arm?", size-x,
             f"除外数が多い群が小さい。{size}−{x}。"),
    )


@topic("negative", "english", "condition", "英語・例外条件　参加資格の二つの例外規定")
def make_negative(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    total = b*6
    late = a+c+2
    return Pair(
        f"Of {total} applicants, {late} applied late. All others qualify. Late applicants qualify only if granted an extension. Among them, {c} hold one.",
        Step("How many qualify under a strict no-exceptions rule?", total-late,
             f"例外がない場合は遅れた全員を除く。{total}−{late}。"),
        Step("How many qualify when the extension exception applies?", total-late+c,
             f"among them は遅れた人の内数。延長許可のある {c} 人だけを戻す。"),
    )


@topic("scale", "english", "compare", "研究英語・単位　ミリ秒と秒をまたぐ処理時間")
def make_scale(r):
    a, b = r.randint(2, 6), r.randint(2, 6)+2
    latency = a*50
    times = b-2
    return Pair(
        f"A single request takes 1 second of computation plus {latency} milliseconds of overhead. Requests are processed sequentially with no overlap.",
        Step("What is the total time per request in milliseconds?", 1000+latency,
             "1秒は1000ミリ秒。固定費を加える。"),
        Step(f"How many seconds do {times} requests take in total?", Fraction(times*(1000+latency), 1000),
             f"sequentially なので時間は加算。{times} 回分をミリ秒から秒に戻す。"),
    )


@topic("office", "english", "mail", "英文メール・時差　時差と開始時刻の変更を含む現地時刻")
def make_office(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    hour = 9+a
    start = (hour+b)%24
    return Pair(
        f"Your interview starts at {hour}:00 in our city. Your local clock is {b} hours ahead of ours. Use a 24-hour clock (midnight = 0).",
        Step("What is the original local start hour for you?", start,
             f"ahead は進んでいるという意味。{hour}+{b} を24で割った余り。"),
        Step(f"If we push it back by {c} hours to a later time, what is your new local start hour?", (start+c)%24,
             f"later なので {c} 時間を足す。翌日に入れば24を引く。"),
    )


@topic("weight", "english", "compare", "英文成績表・配点　異なる配点での合計と必要点")
def make_weight(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    written = 50+4*a
    oral = 60+3*b-1
    target = 60+3*a
    return Pair(
        f"The written test counts for 60% and the interview for 40%. Your written score is {written}/100. Your interview score is {oral}/100.",
        Step("What is your weighted score out of 100?", Fraction(3*written+2*oral, 5),
             f"配点を掛けて足す。({written}×3 + {oral}×2)/5。"),
        Step(f"If the two parts count equally instead, what minimum interview score would yield {target} overall with the same written score?", 2*target-written,
             f"均等なら2科目合計が {2*target} 必要。筆記の {written} を引く。"),
    )


@topic("interval", "english", "compare", "英文グラフ・不確実性　誤差幅と区間の重なる長さ")
def make_interval(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    x = 10*b
    y = x+c
    return Pair(
        f"The plot reports A as {x} ± {a} and B as {y} ± {a}. Each bar extends equally in both directions.",
        Step("What is the full width of the interval for A?", 2*a,
             "± は片側の幅。全幅はその2倍。"),
        Step("What is the length of the overlap between the intervals?", max(0, 2*a-c),
             f"右端の小さい方 {x+a} から左端の大きい方 {y-a} を引き、負なら0にする。"),
    )


@topic("survey", "english", "reading", "研究英語・複数回答　複数回答の重なりと未選択者数")
def make_survey(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    x, y = b*3, a*4
    union = x+y-a
    return Pair(
        f"Of {union+c} respondents, {x} selected A, {y} selected B, and {union} selected at least one of the two. Multiple selections were allowed.",
        Step("How many selected both options?", a,
             f"at least one は和集合。{x}+{y}−{union} が重なり。"),
        Step("How many selected neither option?", c,
             "neither はどちらも選ばなかった人。全体から和集合を引く。"),
    )


@topic("budget", "english", "condition", "英文要項・旅費　支給上限と自己負担額")
def make_budget(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    cap, travel, meals = 100*b, 100*b+30*a, 10*c
    return Pair(
        f"We reimburse transport up to {cap} dollars per traveler. Meals are not covered. You spent {travel} dollars on transport and {meals} on meals.",
        Step("How many dollars can you claim?", cap,
             "up to は支給上限。交通費は上限を超え、食費は対象外。"),
        Step("How many dollars must you cover yourself after reimbursement?", travel+meals-cap,
             f"自己負担は上限超過分と食費の合計。{travel}−{cap}+{meals}。"),
    )


@topic("repeat", "english", "abstract", "実験手順の英語　練習ブロックを除いた試行数と集計件数")
def make_repeat(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"Each of {c} participants completed one practice block followed by {a} test blocks of {b} trials each. Exclude practice. Discard exactly {c} test trials per participant.",
        Step("Before discarding test trials, how many test trials did each participant complete?", a*b,
             f"followed by 以降の本試行だけを数え、{a}×{b}。"),
        Step("After exclusions, how many trials remain across all participants?", c*(a*b-c),
             f"per participant なので各人から {c} 件を引き、その後に {c} 人分を掛ける。"),
    )


@topic("threshold", "english", "condition", "英語・境界条件　at least と more than の対象件数")
def make_threshold(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"Test scores are integers. Of the applicants, {c} scored below 70, {a} scored exactly 70, and {b} scored above 70.",
        Step("How many scored at least 70?", a+b,
             f"at least は境界を含む。70点ちょうどの {a} 人も数える。"),
        Step("How many scored more than 70?", b,
             "more than は境界を含まない。70点を超えた人だけ。"),
    )


@topic("split", "english", "abstract", "研究英語・評価分割　参加者単位の学習用と評価用データ件数")
def make_split(r):
    a, b, c = r.randint(2, 6), r.randint(2, 6)+2, r.randint(2, 6)+1
    return Pair(
        f"Each of {a+c} participants contributed {b} records. All records from {c} participants were held out for evaluation. The remaining participants were used for training.",
        Step("How many records were in the training set?", a*b,
             f"held out の参加者を除いた {a} 人分が学習用。"),
        Step("How many records were in the evaluation set?", c*b,
             f"評価用の参加者ごとに全件を残し、{c}×{b} 件。"),
    )
