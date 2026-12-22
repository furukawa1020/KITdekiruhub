# KITdekiruhub

情報系の大学院を併願する人のための、日本語の学習コーチ。今日使える時間と志望先を入力すると、試験までの日数、これまでの正誤、復習予定から次の1問を選びます。解いた後は解説を読み、次の問題へ。忙しい日は5分で一区切りにできます。

Python 3.11 以上の標準ライブラリで動きます。インストール後の通信、APIキー、外部AIは不要です。学習記録は端末内のSQLiteに保存します。

## 最初の5分

ターミナルで実行します。Windowsで `python3` が見つからない場合は `py` を使ってください。

```sh
git clone https://github.com/furukawa1020/KITdekiruhub.git
cd KITdekiruhub
python3 -m kit setup
```

1. 筑波の情報理工、筑波のリスク・レジリエンス、東大のコンピュータ科学を併願する場合は `1,2,3` を入力します。
2. 試験日は `YYYY-MM-DD` で入力します。未定なら各校で Enter を押してください。
3. 基本時間を分単位で入力します。初期値は30分です。

最初は `python3 -m kit diagnose --count 3` で基礎を確認します。次回からはこのフォルダで `python3 -m kit` を実行し、数字で選びます。すぐ始めたい日はこの1行です。

```sh
python3 -m kit coach --quick
```

| 演習中の入力 | 動作 |
|---|---|
| 解答して Enter | 短答を採点し、根拠とともに表示 |
| `?` | ヒントを表示。正解しても自力正解とは別に扱う |
| `:a` | 解答例を読んで要復習にする |
| `:s` | この問題を保留して次へ |
| `:q` | 終了。すでに採点した記録は残る |

数値は `0.5` と `1/2` のような厳密に等しい答えを受け付けます。近似値や数式は自動計算しません。英作文・口述・通常演習での実装は自己評価です。手元に書くか話して Enter を押し、観点に沿って 2（説明できた）、1（部分的）、0（再挑戦）から選びます。音声は取得しません。

## 志望先別の使い方

2027年度の一般入試・夏入試の公開情報を参考にしています。教材は独自の短問で、公式問題の転載はありません。日程、提出できる英語試験の種類、有効期間、事前相談・内諾、選抜方式は必ず受験年度の募集要項で確認してください。日程は自動登録されません。

| コース | 参照した内容 | 練習例 |
|---|---|---|
| [筑波・情報理工](https://www.cs.tsukuba.ac.jp/admission.html) | 外部英語100点、口述400点。解析・線形代数・離散構造と論理・プログラミング基礎 | `python3 -m kit tsukuba` で4分野を準備15分・口頭回答2分で練習 |
| [筑波・リスク・レジリエンス工学](https://www.risk.tsukuba.ac.jp/admission.html) | 外部英語200点、口述300点。専門分野と志望の説明 | `python3 -m kit oral --risk` で損失、回復力、研究動機を深掘り |
| [東大情報理工・コンピュータ科学](https://www.i.u-tokyo.ac.jp/edu/entra/2027_ag_m_j.pdf) | 夏の数学、TOEFL、専門筆記、口述 | `python3 -m kit written --minutes 15` で線形代数・解析・確率統計を各1問 |

[筑波大学の博士前期課程募集要項](https://www.ap-graduate.tsukuba.ac.jp/course/sie/first_all/)も参照してください。時間演習では経過時間を測り、終了時に超過を表示します。時間切れで入力を打ち切ることはありません。実際の入試の難度・出題数・合否を再現するものではありません。

### 研究計画から口述へ

```sh
python3 -m kit research
python3 -m kit research question
python3 -m kit research metric
python3 -m kit oral --risk --count 2
```

例えば「通知を減らすと、重要な見逃しは増えるか」を問いにしたら、指標には「通知件数と見逃し率を同じ条件で比較する」と書きます。面接では関連項目のメモを表示し、自己評価に応じて追加質問か言い直しを促します。研究計画を分けたい場合は `research` と `oral` の両方に同じ `--name 計画名` を付けます。

### 英語とコーディング

| 目的 | コマンド |
|---|---|
| 英語だけ10分 | `python3 -m kit coach --focus english --minutes 10` |
| 語彙、文法、読解、研究の英語説明 | `python3 -m kit practice vocab9 gram6 read4 talk1` |
| 外部試験の実測値と目標の記録例 | `python3 -m kit scores TOEIC-LR 500 --goal 700 --date 2026-09-01` |
| 別の尺度の履歴 | `python3 -m kit scores TOEFL-6` |
| コードを紙で追う | `python3 -m kit practice prog5 prog7` |
| 実装課題とサンプル入力 | `python3 -m kit code code3`。詰まったら `--hint 1`、解法は `--hint 2` |
| 自作ファイルの採点 | `python3 -m kit judge code3 my_solution.py` |
| 時間を測って実装する | `python3 -m kit challenge code3 --minutes 10` で表示されたファイルを編集し、`python3 -m kit challenge code3 --submit` |

採点時にヒントを使った場合は `--hint` を付けて申告します。時間制限つきの提出は1回で終了し、再挑戦では別ファイルを作成します。締切を過ぎるとケース通過でも要復習になります。採点は標準出力の両端の空白を除いて比較し、各ケース2秒、出力4096バイトまでです。6課題、合計27ケースは基本動作の確認用です。大規模入力での速度や解法の正しさを保証しません。

**実行するのは自分で書いた信頼できるPythonコードだけにしてください。** `judge` と `challenge --submit` はこの端末の権限でプログラムを起動します。サンドボックス機能はありません。通常のコーチや復習では解答ファイルを自動実行しません。

## 計画の仕組みと調整

- 各校の練習配分を合計1にそろえ、試験が近いほど比重を高くします。併願先で共通する科目は合算します。配分は練習の目安で、入試の公式配点や合格確率とは異なります。
- 未着手・自力正解率・難度・最近使った時間・復習期日で並べ、残り時間に収まる問題を選びます。日程未定の学校も対象です。試験日を過ぎた学校は外します。
- 誤答・ヒント利用は翌日、自力正解は2、5、10、21、42日後へ段階的に延長します。同じ日に同じ問題を繰り返しても段階は上がりません。予定日以降は `review` からも解き直せます。
- 科目集計は各問題の最新結果、週報は各演習の結果が対象です。自己評価も含みます。過去問と外部試験の点数は別集計で、自動選題には使いません。

| 操作 | コマンド例 |
|---|---|
| 登録候補と参照先を見る | `python3 -m kit profile` |
| 個別に登録 | `python3 -m kit profile risk`。既存の配分を初期値に戻すときだけ `--reset` |
| 学校を追加・日程を変更 | `python3 -m kit target 志望校A 2030-08-01`。日付は架空の例。学校名だけなら日程未定に変更 |
| 配分を全置換 | `python3 -m kit weights 志望校A english=4 oral=3 risk=2 code=1` |
| 休日だけ変更 | `python3 -m kit budget 45 土日`。0で休養日。曜日指定は基本時間より優先 |
| 今日の候補と選定理由 | `python3 -m kit today`。英語だけなら `--focus english`、5分なら `--quick` |
| 今日から7日間の仮予定 | `python3 -m kit week` |
| 出願・面談の期限を登録 | `python3 -m kit deadline 2030-06-01 研究室面談`。完了時は `python3 -m kit deadline --done 1` の番号を置換 |
| 予定表に書き出す | `python3 -m kit calendar ~/study.ics` |
| 問題検索 | `python3 -m kit list linear --level 2`、`python3 -m kit list --find 再帰` |
| 数学の値を変えて再演習 | `python3 -m kit vary prob --seed 9`。番号を省くとランダム。linear、analysis、prob に対応 |
| 復習予定・開始 | `python3 -m kit review --all`、`python3 -m kit review --start` |
| 最新の記録と科目別の自力正解率 | `python3 -m kit history`、`python3 -m kit mastery` |
| 間違いの原因を記録 | `python3 -m kit notes` の番号を見て `python3 -m kit notes 1 計算` |
| 過去問の年度、大問、得点、満点を記録 | `python3 -m kit papers 志望校A 2025 Q1 6 10`。同じ年度・大問は最新結果で集計 |
| 前週との比較 | `python3 -m kit report` |
| 自作問題のサンプルを作成・検査 | `python3 -m kit custom --init`、編集後に `python3 -m kit custom` |

標準教材は125問。英語45問、数学25問、離散・プログラミング基礎・アルゴリズム・計算機33問、リスク評価8問、研究・口述8問、実装6問です。科目の指定名は `linear analysis prob logic trace algo systems risk english oral code` です。

## 保存と検証

- 保存先はホームディレクトリの `.kit` です。環境変数 `KIT_HOME` で変更できます。成績、研究メモ、締切は平文のローカルデータです。公開リポジトリの外で管理してください。
- `python3 -m kit backup ~/study.sqlite3` でDBを新規保存。`python3 -m kit backup ~/study.sqlite3 --restore-to ~/kit-restored` で新しいフォルダへ復元後、そこに `KIT_HOME` を設定します。自分で作ったバックアップのみを使ってください。追加教材 `questions.txt` と解答フォルダ `solutions` は別途コピーしてください。
- `python3 -m kit doctor` で環境、保存先、DB、教材を確認します。コマンド別の引数は `python3 -m kit coach --help` のように確認できます。
- テストはリポジトリ直下で `python3 -m unittest discover` を実行します。テスト用データは一時ディレクトリに分離されます。
