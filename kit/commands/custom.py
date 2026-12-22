from kit.bank import bank
from kit.cli import command
from kit.db import home

SAMPLE = "my1|linear|1|2|単位行列の行列式は？|1|対角行列として見る。|対角成分はすべて1。"


def run(args):
    file = home() / "questions.txt"
    print("個人用教材", file)
    if args.init:
        home().mkdir(mode=0o700, exist_ok=True, parents=True)
        with file.open("x", encoding="utf-8") as out:
            out.write("# id|subject|level|minutes|prompt|answer~alternative|hint|explanation\n")
            out.write(SAMPLE + "\n")
    print(f"読み込み成功 ｜ 合計 {len(bank())}問")


def register(group):
    p = command(group, "custom", "手元の追加問題を検証する", run)
    p.add_argument("--init", action="store_true", help="サンプルを新規作成")
