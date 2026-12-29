"""The first option is the key. The UI randomizes the presentation order."""
LESSONS = {}


def lesson(name, *items):
    if name in LESSONS or len(items) != 3:
        raise ValueError(name)
    for prompt, choices, why in items:
        if len(choices) != 3 or len(set(choices)) != 3 or not all((prompt,*choices,why)):
            raise ValueError(prompt)
    LESSONS[name] = items


lesson("相関と因果",
       ('A survey found that students who used reminders submitted more assignments. Which statement stays within the evidence?',
        ('Reminder use was associated with more submissions.',
         'Reminders caused students to submit more work.',
         'Every student benefited from reminders.'),
        '調査で確認できたのは関連です。was associated with は因果関係や全員への効果まで断定しません。'),
       ('Teams chose their own tools. More experienced teams preferred tool A. What complicates a causal claim?',
        ('Experience may explain part of the difference.',
         'The teams were randomly assigned.',
         'Experience was identical across the teams.'),
        '経験の差がツールの選択と成績の両方に影響している可能性があります。自分で選ぶことは無作為割付とは異なります。'),
       ('Which change would most directly address self-selection in a follow-up trial?',
        ('Randomly assign participants to the two tools.',
         'Allow each person to choose a tool again.',
         'Collect more reviews from users of tool A only.'),
        'randomly assign は無作為に割り付けるという意味です。参加者自身の選択で群が決まる仕組みを変えられます。'))


lesson("割合と増減",
       ('The response rate rose from 40% to 50%. What is the absolute difference?',
        ('10 percentage points',
         '25 percentage points',
         '50 percentage points'),
        '二つの百分率の差は 50−40 で10ポイント。相対変化は元の40で割ります。'),
       ('The time fell from 80 seconds to 60 seconds. How large was the relative decrease?',
        ('25%',
         '20%',
         '75%'),
        '短縮した20秒を元の80秒で割ると25％。75％は短縮後の所要時間の比です。'),
       ('Group A had 30 errors and group B had 20. Use group B as the baseline.',
        ('A had 50% more errors than B.',
         'B had 50% more errors than A.',
         'A had twice as many errors as B.'),
        '基準となる B の20件に対して10件多いため、10/20=50％です。twice なら40件になります。'))


lesson("研究報告の時制",
       ('We ___ the pilot last March.',
        ('completed',
         'have completed',
         'will complete'),
        'last March は完了した過去の時点を指定しています。単純過去形を使います。'),
       ('We began in May and are still gathering data. We ___ responses since May.',
        ('have been collecting',
         'would collect',
         'will have collected'),
        'since May が開始点で、今も続く活動なので現在完了進行形が合います。'),
       ('The next phase starts tomorrow. We ___ the remaining samples next week.',
        ('will analyze',
         'analyzed',
         'had analyzed'),
        'next week はこれからの予定です。過去の出来事よりさらに前を示す過去完了形は使いません。'))


lesson("応募条件と例外",
       ('Applicants must attend in person unless they receive written permission. Ken has no permission. What must he do?',
        ('Attend in person.',
         'Attend online.',
         'Choose either format freely.'),
        'unless は例外の条件を示します。許可がないため、対面参加の原則が適用されます。'),
       ('An application is reviewed only if the fee has been paid. The fee has been paid. What follows?',
        ('One necessary condition has been met.',
         'Review is guaranteed.',
         'Admission is guaranteed.'),
        'only if 以下は必要条件です。支払いだけで審査や合格が確約されるとは書かれていません。'),
       ('If your file is complete, we will send a receipt. Your file is complete. What is promised?',
        ('A receipt.',
         'A place in the program.',
         'A fee refund.'),
        'if 以下が成立したときの約束は主節にあります。receipt は受領確認で、入学許可ではありません。'))


lesson("指示語の参照先",
       ('The sensors sent readings to a server. It stored them for one hour. What does “them” refer to?',
        ('The readings.',
         'The sensors.',
         'The server.'),
        'サーバーが受け取って保存した対象は readings です。it は単数の server を指します。'),
       ('The error rate for A was lower than that for B. What does “that” replace?',
        ('The error rate.',
         'The name of method A.',
         'The number of experiments.'),
        '比較しているものをそろえると the error rate for B となり、同じ名詞句を that で置き換えています。'),
       ('No participant completed the final task. This led us to shorten it. What does “This” mean?',
        ('Nobody finished the final task.',
         'The researchers shortened the task.',
         'Everyone completed the study.'),
        'This は前文で述べた出来事全体を指し、短縮したことはその結果です。'))


lesson("論理をつなぐ表現",
       ('The new device was cheaper. ___, it required more maintenance.',
        ('However',
         'Therefore',
         'For example'),
        '低価格という利点と保守が増える欠点を対比しています。逆接の However が合います。'),
       ('All sessions required a network connection. The network was down. ___, the sessions were postponed.',
        ('As a result',
         'In contrast',
         'For instance'),
        'ネットワークが使えないため延期された、という原因と結果の流れです。'),
       ('The survey measured accuracy. ___, it measured completion time.',
        ('In addition',
         'Nevertheless',
         'Instead'),
        '二つの測定項目を並べる文です。Instead を使うと前の項目を置き換えた意味になります。'))
