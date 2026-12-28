"""Original two-part reading questions. Each has one directly supporting sentence."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    topic: str
    title: str
    lines: tuple
    prompt: str
    choices: tuple
    answer: str
    citation: int
    feedback: tuple

    def grade(self, choice, line):
        if choice not in ("A", "B", "C") or not 1 <= line <= len(self.lines):
            raise ValueError("答えと、その根拠となる文番号を一つずつ選んでください。")
        return choice == self.answer, line == self.citation


ITEMS = {}


def passage(key, title, lines, questions):
    for i, (prompt, choices, answer, citation, reasons) in enumerate(questions, 1):
        qid = f"{key}-{i}"
        if (qid in ITEMS or len(set(choices)) != 3 or len(reasons) != 3 or
                answer not in ("A", "B", "C") or not 1 <= citation <= len(lines)
                or not all((*lines, *choices, *reasons, prompt))):
            raise ValueError(f"読解教材を確認してください {qid}")
        ITEMS[qid] = Item(key, title, lines, prompt, choices, answer, citation, reasons)


passage("visit", "見学会の案内", (
    'Thank you for signing up for our lab tour.',
    'The tour begins at 10 a.m. in the main hall.',
    'Please collect your badge at the library desk before the tour.',
    'Visitors without a student card can show a passport instead.',
    'After the tour, lunch is available in the garden.',
), (
    ('Where should visitors pick up their badges?',
     ('In the main hall', 'At the library desk', 'In the garden'), 'B', 3,
     (
         'main hall はツアーの集合場所です。受け取る動作を探します。',
         'collect と pick up はどちらも受け取る意味です。',
         'garden は昼食の場所です。before と after に注目しましょう。',
     )),
    ('What may replace a student card?',
     ('A badge', 'A lunch ticket', 'A passport'), 'C', 4,
     (
         '名札は受け取るものです。身分証の代わりに何を示せるかを探します。',
         '昼食への言及はありますが、食券については書かれていません。',
         'instead は学生証の代わりに使えるものを示しています。',
     )),
))


passage("deadline", "応募手続き", (
    'Registration for the student workshop opens on May 3.',
    'Complete the online form by May 12 to reserve a place.',
    'You may upload your project summary until May 18, even if the form has already closed.',
    'We will announce the review results on June 1.',
    'No printed copies are needed.',
), (
    ('When is the last day to reserve a place?',
     ('May 12', 'May 18', 'June 1'), 'A', 2,
     (
         'reserve a place と直接結びつく締切を選びます。',
         'May 18 は要旨を出す期限で、参加枠を確保する日ではありません。',
         'June 1 は結果の発表日です。',
     )),
    ('What can a registered student still do on May 15?',
     ('Submit a new registration', 'Upload a project summary', 'Read the review results'), 'B', 3,
     (
         '申込フォームは12日までです。完了した申込とは区別します。',
         'even if 以下が、フォームの締切後でも要旨を追加できることを示します。',
         '結果発表は6月です。5月15日にはまだ読めません。',
     )),
))


passage("exception", "利用条件", (
    'The study room is normally open from 8 a.m. to 8 p.m.',
    'On Fridays it closes at 5 p.m. for cleaning.',
    'All users must book a seat online unless they are attending a staff-led class.',
    'Class participants need only show their course email at the door.',
    'The door locks automatically at closing time.',
), (
    ('When does the room close on Friday?',
     ('8 a.m.', '8 p.m.', '5 p.m.'), 'C', 2,
     (
         '8 a.m. は開始時刻です。open と close を区別します。',
         'normally が付く一般則より、金曜日に限定した文を優先します。',
         'On Fridays の後に例外の閉室時刻が明記されています。',
     )),
    ('Which item is sufficient for admission to a staff-led class?',
     ('The course email', 'A printed reservation', 'A cleaning pass'), 'A', 4,
     (
         'need only が必要なものを限定しています。',
         'オンライン予約の原則から、このクラスの参加者は除かれます。',
         'cleaning は時間変更の理由です。入室に必要な証明ではありません。',
     )),
))


passage("figures", "数値の比較", (
    'We tested two versions of a scheduling tool.',
    'The share of users who finished on time rose from 40% to 50%.',
    'Both versions were tested by 200 people each.',
    'The median task time dropped by two minutes to eight minutes.',
    'No changes were made to the task instructions.',
), (
    ('By how many percentage points did the share increase?',
     ('25', '10', '50'), 'B', 2,
     (
         '25は元の40を基準にした相対増加率です。ポイント差は引き算です。',
         '50 − 40 = 10 ポイント。割合の差を問う表現です。',
         '50は改善後の値です。変化量には改善前の値も使います。',
     )),
    ('What was the original median task time?',
     ('2 minutes', '8 minutes', '10 minutes'), 'C', 4,
     (
         'by が表すのは変化量です。',
         'to が表すのは変化後の値です。',
         '8分に2分の短縮分を戻すと、元は10分です。',
     )),
))


passage("causal", "因果関係", (
    'Students chose whether to enable reminders in a study app.',
    'Those who enabled reminders completed more exercises on average.',
    'Because motivation may influence both the choice and the outcome, the difference alone cannot establish a causal effect.',
    'Next year, the researchers plan to assign reminders at random.',
    'The app did not record the content of students’ notes.',
), (
    ('Which statement best describes the authors’ caution?',
     ('Reminders always reduce motivation.', 'Students were randomly assigned.', 'Motivation might explain the observed difference.'), 'C', 3,
     (
         'may は可能性を示す語です。意欲が下がったとは書かれていません。',
         '無作為割り付けは次年度の予定です。',
         '選択と結果の両方に意欲が影響すると、通知自体の効果とは断定できません。',
     )),
    ('What change is planned for the next study?',
     ('Random assignment', 'Reading personal notes', 'Eliminating all reminders'), 'A', 4,
     (
         'at random は無作為にの意味で、今後の手順を示します。',
         'メモの内容は記録していません。次年度に読む計画もありません。',
         '割り付け方法を変える計画で、通知を全員から取り除くわけではありません。',
     )),
))


passage("scope", "研究対象の範囲", (
    'A team examined a voice interface for laboratory work.',
    'All 24 volunteers were experienced technicians at one hospital.',
    'They completed simulated tasks in a quiet room.',
    'The team found fewer input errors with voice commands than with a keyboard.',
    'Whether the advantage persists in a noisy ward remains unknown.',
), (
    ('Who took part in the study?',
     ('Patients at several hospitals', 'Experienced technicians at one hospital', 'Newly hired nurses'), 'B', 2,
     (
         '病院の数も参加者の職種も異なります。',
         'All 24 が対象全員の経験と勤務地を限定します。',
         'experienced は経験が豊富という意味です。nurses とは書かれていません。',
     )),
    ('Which setting still needs to be tested according to the authors?',
     ('The quiet simulation room', 'The original laboratory task', 'A noisy hospital ward'), 'C', 5,
     (
         '静かな環境はすでに試されています。',
         '実施済みの課題と、結論が保留された環境を区別しましょう。',
         'remains unknown の主語は、騒がしい病棟でも利点が続くかどうかです。',
     )),
))


passage("recovery", "障害からの復旧", (
    'An outage began at 09:10 when a power supply failed.',
    'A backup server restored read-only access at 09:25.',
    'Users could not edit their records until full service resumed at 10:05.',
    'The team published its incident report at noon.',
    'It will test the backup server every month.',
), (
    ('What first became available at 09:25?',
     ('Viewing records', 'Editing records', 'The incident report'), 'A', 2,
     (
         'read-only は読み取りだけが可能な状態です。',
         '読み取りと書き込みは段階的に復旧しています。',
         '報告書の公開は正午です。',
     )),
    ('When could users modify their records again?',
     ('09:10', '10:05', '12:00'), 'B', 3,
     (
         '障害が始まった時刻です。',
         'could not ... until はその時点まで不可能だったことを示します。',
         '公開時刻と機能が戻った時刻を分けて読んでください。',
     )),
))


passage("alerts", "警報の性能", (
    'A monitoring system was evaluated for one week.',
    'Of 20 actual incidents, the system detected 15 and missed five.',
    'It also produced ten false alarms during normal operation.',
    'Reviewing each false alarm took the operator three minutes.',
    'The evaluation did not measure the cost of a missed incident.',
), (
    ('What proportion of actual incidents did the system miss?',
     ('75%', '50%', '25%'), 'C', 2,
     (
         '15件は検出できた件数です。',
         '誤報の10件を実際の事象の数に含めていませんか。',
         '実際の20件のうち見逃しは5件。5を20で割ります。',
     )),
    ('How long did one false alarm take to review?',
     ('Ten minutes', 'Three minutes', 'Thirty minutes'), 'B', 4,
     (
         '10は誤報の件数です。',
         'each は1件当たりの時間を表します。',
         '30分は合計です。設問の one が単位を限定しています。',
     )),
))


passage("contrast", "筆者の結論", (
    'The new display reduced the number of interruptions during writing.',
    'However, several participants failed to notice urgent messages.',
    'For this reason, we recommend retaining a separate signal for urgent messages.',
    'The current study lasted only two days.',
    'A longer trial is planned before the display is released.',
), (
    ('What do the authors recommend?',
     ('Blocking every notification', 'Keeping a separate urgent signal', 'Removing the display immediately'), 'B', 3,
     (
         '中断が減った結果から、全通知を止める提案までは導けません。',
         'recommend の目的語を確認します。retaining と keeping は同じ意味です。',
         '改善案は重要な連絡の経路を残すことです。即時撤去とは述べていません。',
     )),
    ('Which problem occurred despite fewer interruptions?',
     ('Some important messages went unnoticed.', 'Writing became slower.', 'The system stopped working.'), 'A', 2,
     (
         'However の後が、利点と同時に生じた問題です。',
         '作業の速度については測定結果がありません。',
         '気づかなかったのは利用者です。システムの停止は述べていません。',
     )),
))


passage("revision", "2通の連絡", (
    'Original email — The design review will take place in Room 204 on Thursday.',
    'Original email — Please bring a printed draft and arrive by 2 p.m.',
    'Update — We have moved the review to Room 310, but the day and arrival time are unchanged.',
    'Update — A digital draft is now acceptable instead of a printed one.',
    'Update — Guests must still sign in at reception.',
), (
    ('Where should the team go for the review after the update?',
     ('Room 204', 'The reception desk', 'Room 310'), 'C', 3,
     (
         '204号室は最初の案内です。更新後の場所を探します。',
         '受付は記名の場所で、会議の場所ではありません。',
         'moved ... to が変更先を指定しています。変更されないのは曜日と集合時刻です。',
     )),
    ('What is now permitted?',
     ('Bringing a digital copy', 'Arriving later than 2 p.m.', 'Skipping guest registration'), 'A', 4,
     (
         'instead of が紙の代わりになる形式を示します。',
         '時刻には unchanged が付いています。',
         'must still は引き続き必要という意味です。',
     )),
))


passage("equipment", "機器の予約", (
    'The imaging room is available to all lab members on weekdays.',
    'Students collecting data for a thesis have priority on Monday mornings.',
    'New users must attend a safety briefing before making a reservation.',
    'Visitors may observe a session only when accompanied by a trained member.',
    'To cancel a booking, contact the lab office by email.',
), (
    ('Who has first choice of a Monday morning slot?',
     ('Visiting researchers', 'Every new user', 'Students gathering thesis data'), 'C', 2,
     (
         '見学の条件と予約の優先順位は別です。',
         '初回利用者には講習が必要です。優先権については述べていません。',
         'first choice は have priority の言い換えです。',
     )),
    ('When can a visitor watch a session?',
     ('When a trained member is present with them', 'After emailing a cancellation', 'On any weekday without a host'), 'A', 4,
     (
         'accompanied by は「同伴されて」の意味です。',
         'メールが必要なのは予約を取り消すときです。',
         'all lab members に訪問者は含まれません。',
     )),
))


passage("withdraw", "研究参加の取りやめ", (
    'We invite you to take part in a six-week diary study.',
    'You may leave the study at any point without giving a reason.',
    'If you leave, we will delete your identifiable diary entries within ten days.',
    'Group averages that have already been published will remain unchanged.',
    'You may still request a copy of the final report by email.',
), (
    ('What will be removed after someone withdraws?',
     ('The final report', 'Diary entries linked to that person', 'All results from the study'), 'B', 3,
     (
         '最終報告は希望すれば受け取れます。',
         'identifiable は個人と結び付けられるという意味です。',
         '削除の範囲は本人の記録に限定されています。',
     )),
    ('Which information will stay as it is?',
     ('Published group averages', 'The departing participant’s identifiable entries', 'Only unpublished averages'), 'A', 4,
     (
         'remain unchanged は変更されないという意味です。',
         '本人と結び付く日誌は削除の対象です。',
         'already been published は公表済みという条件です。',
     )),
))


passage("scores", "試験結果の送付", (
    'Your application form is due on 2 May.',
    'We allow official language test results to arrive until 9 May.',
    'Only results sent directly by the testing agency will be accepted.',
    'You may upload a screenshot for your own reference, but it does not count as an official result.',
    'Interview invitations will be sent on 16 May.',
), (
    ('What is the last day on which a test result may arrive?',
     ('2 May', '9 May', '16 May'), 'B', 2,
     (
         '願書の提出期限を聞いているわけではありません。',
         'until の直後が結果の到着期限です。',
         '面接案内の送信日です。',
     )),
    ('Who must send a valid test result?',
     ('The applicant', 'An interviewer', 'The testing agency'), 'C', 3,
     (
         '本人が送る画像には公式結果としての効力がありません。',
         '面接担当者は結果の送付元に指定されていません。',
         'Only と directly by で送付元を限定しています。',
     )),
))


passage("calibrate", "測定値の補正", (
    'We checked two temperature sensors against a reference instrument.',
    'Sensor A read two degrees higher than the reference throughout the trial.',
    'Sensor B showed no consistent error.',
    'The correction was applied only to readings from A taken before the battery replacement.',
    'We have scheduled another check for next month.',
), (
    ('How did A differ from the reference?',
     ('Its readings were two degrees too high.', 'It was accurate on average.', 'Its readings were two degrees too low.'), 'A', 2,
     (
         'higher than は基準より高く出たことを示します。',
         '一貫したずれがなかったのは B です。',
         '高低の方向を確認します。',
     )),
    ('Which readings were adjusted?',
     ('All readings from B', 'Readings from A before its battery was changed', 'Only readings taken next month'), 'B', 4,
     (
         'only が対象を A に限定します。',
         'before the battery replacement は電池交換前という条件です。',
         '来月の予定は再点検です。',
     )),
))


passage("shuttle", "運行の一時変更", (
    'The campus train is suspended because of a signal fault.',
    'Engineers expect service to resume by noon, although this is not guaranteed.',
    'Until then, a free shuttle leaves the east gate every twenty minutes.',
    'Passengers heading to the hospital should instead take bus 6 from the library.',
    'The parking lot remains open.',
), (
    ('What does the notice say about the train?',
     ('It will definitely run at noon.', 'It will stop at noon.', 'It may be running again by noon.'), 'C', 2,
     (
         'not guaranteed は確約を否定します。',
         'resume は再開するという動詞です。',
         'expect は見込みを述べます。may がその不確実性を残します。',
     )),
    ('What should a hospital visitor do?',
     ('Take bus 6 at the library', 'Wait at the east gate for the free shuttle', 'Ask an engineer for a ride'), 'A', 4,
     (
         'instead の前にある目的地の条件に注目します。',
         '無料便は一般の案内です。病院行きには別の指示があります。',
         '技術者の役割は復旧作業です。',
     )),
))


passage("pilot", "試験導入の解釈", (
    'We compared two teams during a four-week trial of a scheduling tool.',
    'The team leads chose whether to adopt the tool before the trial began.',
    'The team using it finished more tasks on time.',
    'Because the teams also differed in staffing, the improvement cannot be attributed to the tool alone.',
    'A larger study is planned.',
), (
    ('How were the teams assigned?',
     ('By drawing lots', 'By a decision made by their leaders', 'By the number of completed tasks'), 'B', 2,
     (
         '無作為な割り付けとは書かれていません。',
         'chose whether to adopt が導入の判断主体を示します。',
         '完了した仕事の数は導入後の比較項目です。',
     )),
    ('Why is the causal conclusion limited?',
     ('The tool was never used.', 'Neither team completed any tasks.', 'Staffing differed between teams.'), 'C', 4,
     (
         'ツールを使ったチームがあります。',
         '期限内の完了件数を比較しています。',
         'because が人員の違いという別の説明を導きます。',
     )),
))


passage("stock", "分割発送のお知らせ", (
    'Thank you for ordering two monitors and three cables.',
    'All three cables were dispatched yesterday in a separate package.',
    'Both monitors are on back order and are expected to ship next week.',
    'No action is needed unless your delivery address has changed.',
    'For address changes, reply to this message before Friday.',
), (
    ('Which items have already been sent?',
     ('Both monitors', 'The full order', 'The three cables'), 'C', 2,
     (
         'モニターは入荷待ちです。',
         'separate package は分割して発送したことを示します。',
         'dispatched は発送済みという意味です。',
     )),
    ('What must someone with a new address do?',
     ('Reply before Friday', 'Cancel the entire order', 'Wait until the monitors arrive'), 'A', 5,
     (
         'For address changes に対応する動作は reply です。',
         '注文を取り消す指示はありません。',
         '発送を待つと返信期限を過ぎます。',
     )),
))


passage("migration", "サービス移行", (
    'The scheduling service will move to a new server on Sunday.',
    'During the move, you can view existing appointments but cannot edit them.',
    'Reminders created before the move will be sent as scheduled.',
    'After the move, all users must sign in again to create new bookings.',
    'The support desk will open at 9 a.m. on Monday.',
), (
    ('Which action is possible during the move?',
     ('Changing an appointment time', 'Checking an existing appointment', 'Editing all reminders'), 'B', 2,
     (
         'cannot edit が時刻の変更を禁止しています。',
         'view は内容を確認することです。',
         '予定どおり送信されることから編集の可否は判断できません。',
     )),
    ('What is required for a new booking after migration?',
     ('Calling the support desk', 'Deleting all previous bookings', 'Signing in again'), 'C', 4,
     (
         '窓口の営業時間は手続きの条件ではありません。',
         '削除は求められていません。',
         'must が再ログインを必要な手順として示します。',
     )),
))


passage("seminar", "発表順の変更", (
    'Original notice: The seminar is set for Wednesday at 3 p.m. in Hall B.',
    'Original notice: The robotics talk will precede the design talk.',
    'Update: The date and room are unchanged, but we will start at 4 p.m.',
    'Update: The design team will now present first because of a travel delay.',
    'Each speaker still has fifteen minutes.',
), (
    ('When will the revised seminar start?',
     ('Wednesday at 4 p.m.', 'Thursday at 4 p.m.', 'Wednesday at 3 p.m.'), 'A', 3,
     (
         '日付はそのままで開始時刻が4時に変わります。',
         'the date ... unchanged は日付を変えていないことを示します。',
         '3時は変更前の予定です。',
     )),
    ('Which group goes first under the new plan?',
     ('The robotics team', 'The design team', 'The travel office'), 'B', 4,
     (
         'precede は変更前の順序です。',
         'now present first が更新後の先頭を示します。',
         '移動の遅れは順序変更の理由です。',
     )),
))


passage("response", "査読への回答", (
    'The reviewer asked us to compare the new interface with a paper checklist.',
    'We added that comparison to Section 4 using the same set of tasks.',
    'Participants completed the tasks faster with the new interface.',
    'However, all participants were experienced users, so the results may not apply to beginners.',
    'We now discuss this limitation in Section 6.',
), (
    ('What comparison did the reviewer request?',
     ('Two groups of beginners', 'The interface and a paper checklist', 'Two different task sets'), 'B', 1,
     (
         '初心者は結果を一般化できるかが問題になった対象です。',
         'asked us to compare の直後に二つの比較対象があります。',
         '同じ課題を使っています。',
     )),
    ('What limits the application of these results?',
     ('Only experienced people took part.', 'The new interface was slower.', 'The discussion section was removed.'), 'A', 4,
     (
         'all participants と so が対象者の偏りと限界を結び付けます。',
         '結果は faster です。',
         '第6節には限界の説明を追加しています。',
     )),
))
