from kit.bank import bank
from .skills import by_skill, name
from .metrics import breakdown, recovery, Score, pace
from .select import transfer_results


def evidence(app, rows):
    from kit.desktop import frame, label, button, rule, PURPLE, SUB, INK, GREEN
    box = app.screen("学習記録", "初見と解き直し", "SKILLS")
    scores = breakdown(rows)
    retried = recovery(rows)
    recovered = sum(when is not None for _, when in retried.values())
    variants = transfer_results(rows)
    label(box, f"後日に自力で解けた問題　{recovered} / {len(retried)}　　"
               f"誤答後の初見類題　{sum(variants.values())} / {len(variants)}", 17, PURPLE, True)
    label(box, "初見は記録上の最初の解答です。自己評価は集計から外しています。", 14, SUB, pady=9)
    row = frame(box)
    button(row, "復習する", app.nav["復習する"].invoke, INK, GREEN)
    button(row, "全科目の記録", app.progress)
    rule(box)
    from kit.db import connect
    from .confidence import calibration
    with connect() as db:
        values = calibration(db, rows)
    if values:
        label(box, "解答前の自信と自力正解", 16, bold=True)
        label(box, "　　".join(f"{key} {ok}/{n} 回" for key, (ok, n) in values.items()), 15, SUB, pady=6)
        rule(box)
    from .priority import weak_groups
    from .hub import start
    weak = weak_groups(rows)
    if weak:
        label(box, "重点技能　直近最大5回の自力正解", 16, bold=True)
        for key, wins, total in weak:
            button(frame(box, pady=4), f"{name(key)}　{wins}/{total} 回　練習する",
                   lambda k=key: start(app, k))
        rule(box)
    times = pace(rows)
    for key, caption in (("code", "実装"), ("english", "英語")):
        if key in times:
            seconds, passed, total = times[key]
            label(box, f"{caption}　中央値 {seconds:g} 秒　　時間内の自力正解 {passed} / {total} 回"
                       f"（{passed/total:.0%}）", 16, bold=True)
        else:
            label(box, caption + "　所要時間は未測定", 16, SUB)
    label(box, "各問の目安時間を使用。実装模試は15分。0秒・自己評価・実行時間のみの記録は除外。", 13, SUB, pady=6)
    rule(box)
    label(box, "技能　　　　　初見の自力正解 / 初見の解答　　再解答　　支援あり", 14, SUB, True)
    for group in by_skill(bank().values()):
        score = scores.get(group, Score())
        if group == "talk":
            continue
        rate = f"{score.unaided} / {score.fresh}" if score.fresh else "未測定"
        label(box, f"{name(group)}　　{rate}　　　再 {score.repeats} 回　　支援 {score.assisted} 回",
              16, pady=4)
