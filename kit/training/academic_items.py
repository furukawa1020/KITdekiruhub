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
