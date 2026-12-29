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


lesson("研究室への面談依頼",
       ('You are writing to a professor for the first time. Ask for a short meeting without assuming they are free.',
        ('Would you be available for a brief meeting next week?',
         'I have booked your time next week.',
         'You must meet me next week.'),
        'Would you be available は都合を尋ねる依頼です。予約済みと断定したり一方的に要求したりしません。'),
       ('The proposed time conflicts with a class. Decline politely and suggest a specific alternative.',
        ('I have a class then. Would Thursday at 2 p.m. JST work for you?',
         'That time is fine. See you then.',
         'I cannot attend at that time.'),
        '事情を短く述べ、代替日時とタイムゾーンを示すと相手が判断できます。断るだけでは代替案がありません。'),
       ('Your professor agreed to Friday at 10 a.m. JST. Confirm the agreed time without changing it.',
        ('Thank you. I look forward to meeting you on Friday at 10 a.m. JST.',
         'Could we move the meeting to Friday afternoon?',
         'I will send you my availability next week.'),
        'I look forward to meeting you は確定した予定を確認する表現です。to の後は動名詞 meeting を使います。'))


lesson("評価実験の比較対象",
       ('Our new model is compared with a simple existing method. That method serves as the ___.',
        ('baseline',
         'deadline',
         'questionnaire'),
        'baseline は新しい手法を評価する基準です。deadline は期限、questionnaire は質問票です。'),
       ('We removed the feedback module and repeated the test to isolate its contribution. What did we run?',
        ('An ablation study.',
         'A recruitment campaign.',
         'A literature review.'),
        '構成要素を取り除いて寄与を調べる実験を ablation study と呼びます。'),
       ('We want to know how quickly people finish a task. Which measure directly answers this question?',
        ('Time to completion.',
         'Number of participants.',
         'Device weight.'),
        'how quickly には完了までの時間が直接対応します。人数や重さだけでは速さは分かりません。'))


lesson("研究の限界と一般化",
       ('We recruited only experienced developers. Which limitation follows?',
        ('The results may not extend to beginners.',
         'The results must hold for all beginners.',
         'No developers participated.'),
        'may not extend to は、観測していない集団への一般化に慎重な表現です。'),
       ('Participants used the prototype for one afternoon. What remains unknown?',
        ('Whether the effect lasts for months.',
         'Whether anyone used the prototype.',
         'Whether the trial lasted less than a year.'),
        '短期の試行だけでは効果の持続性を判断できません。whether は「〜かどうか」です。'),
       ('All tests took place in a quiet lab. Which follow-up addresses this specific limitation?',
        ('Repeat the study in noisy workplaces.',
         'Use a different font in the same quiet room.',
         'Remove all questions from the survey.'),
        '静かな実験室という環境の制約を調べるには、現場の騒音など異なる条件で試します。'))


lesson("研究参加とデータ共有",
       ('The invitation says, “Joining is optional and has no effect on your grade.” What does this mean?',
        ('Students may decline without a grade penalty.',
         'Only students with high grades may join.',
         'All students are required to join.'),
        'optional は任意という意味です。参加しないことが成績に影響するとは書かれていません。'),
       ('The study note says, “You may leave at any point during the session.” When may a participant leave?',
        ('At any time during the session.',
         'Only before the session begins.',
         'Only after the final task.'),
        'at any point は途中のどの時点でも、という意味です。測定開始前だけという制限はありません。'),
       ('The protocol states, “Only group averages will be shared with supervisors.” What will supervisors receive?',
        ('Summary statistics for the group.',
         'Individual responses with names removed.',
         'The original audio recordings.'),
        'only が共有範囲を限定しています。名前を消した個票も、集団の平均とは異なります。'))


lesson("査読コメントへの回答",
       ('A reviewer asked for the sample size. You added it to Section 3. Which response identifies the change and its location?',
        ('We now report the sample size in Section 3.',
         'We appreciate this suggestion.',
         'We will collect a new sample next year.'),
        'now report と in Section 3 を組み合わせると変更内容と修正箇所を明示できます。'),
       ('You cannot run the requested field trial before revision. Give an accurate response and state how you addressed the limitation.',
        ('We could not run the field trial, so we narrowed our claims in Section 5.',
         'The field trial confirmed our results.',
         'We ran all requested experiments.'),
        '実施していない実験は結果として報告しません。narrowed our claims は主張の範囲を狭めたことを伝えます。'),
       ('A table listed 18 rather than 81. The analysis already used 81. Which reply is accurate?',
        ('We corrected the table to 81. The analysis is unchanged.',
         'We changed the analysis to use 18.',
         'We excluded 63 participants.'),
        '表の表示と実際に使った数値を分けて説明します。unchanged は変更がないという意味です。'))


lesson("英語口述の答え方",
       ('An interviewer asks, “Why did you study interruptions?” Which answer directly gives a motivation?',
        ('Students told us that alerts broke their concentration.',
         'We used Python for the analysis.',
         'We recruited 24 students.'),
        'Why は動機を尋ねています。実装言語や人数よりも、出発点となった困りごとを答えます。'),
       ('“What is new compared with the timer you used as a baseline?” Choose a direct comparison.',
        ('Unlike the fixed timer, our method waits for a pause in typing.',
         'Our study took three weeks.',
         'We plan to present the work in June.'),
        'Unlike で比較対象を示し、どの仕組みが違うのかを具体的に説明しています。'),
       ('“How would you test whether the effect persists?” Choose a concrete next step.',
        ('I would repeat the measurements after six weeks.',
         'The initial effect was large.',
         'I chose the topic because it interested me.'),
        '持続性を問う質問なので、再測定の時点と方法を示します。初回の効果量だけでは答えになりません。'))
