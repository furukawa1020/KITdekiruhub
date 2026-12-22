"""Reference tracks, not admission predictions. Weights allocate practice, not points."""
from kit.cli import command
from kit.db import connect
from .targets import save, targets, paused
from .subjects import replace, weights

SIE = "https://www.ap-graduate.tsukuba.ac.jp/course/sie/first_all/"
TRACKS = {
    "tsukuba": ("筑波・情報理工", "一般｜外部英語100・口述400。数学と情報基礎の試問あり。",
                SIE + "\nhttps://www.cs.tsukuba.ac.jp/admission.html",
                dict(english=20, linear=15, analysis=15, logic=15, trace=15, oral=20)),
    "risk": ("筑波・リスク・レジリエンス工学", "一般｜外部英語200・口述300。専門と志望を説明。",
             SIE + "\nhttps://www.risk.tsukuba.ac.jp/admission.html", dict(english=40, risk=20, oral=40)),
    "tokyo": ("東大・コンピュータ科学", "夏｜数学・TOEFL・専門筆記・口述。",
              "https://www.i.u-tokyo.ac.jp/edu/entra/2027_ag_m_j.pdf",
              dict(english=20, linear=12, analysis=12, prob=12, algo=14, systems=12,
                   logic=5, code=5, oral=8)),
}


def apply(db, key, exam=None, reset=False):
    name, _, _, defaults = TRACKS[key]
    if name in paused(db):
        db.execute("DELETE FROM paused WHERE name=?", (name,))
    if not any(r["name"] == name for r in targets(db)) or exam:
        save(db, name, exam)
    if reset or not weights(db, name):
        replace(db, name, defaults)


def run(args):
    print("2027年度修士・博士前期の参考情報 ｜ 受験年度の募集要項を必ず確認")
    for key, (name, info, url, values) in TRACKS.items():
        if not args.key or args.key == key:
            print(f"\n{key}  {name}\n{info}\n{url}")
            print("練習時間の配分例（公式配点とは別）", *[f"{s}={w}" for s, w in values.items()])
    if args.key:
        with connect() as db:
            apply(db, args.key, args.exam, args.reset)
            print("登録しました。target で一覧を確認できます。")


def register(group):
    p = command(group, "profile", "募集要項の参照と学習配分例の登録", run)
    p.add_argument("key", nargs="?", choices=TRACKS)
    p.add_argument("exam", nargs="?", metavar="YYYY-MM-DD")
    p.add_argument("--reset", action="store_true", help="既存の配分を初期値に戻す")
