import sqlite3
from contextlib import closing
from pathlib import Path

from kit.cli import command
from kit.db import connect

STAMP = 0x4B495431


def copy(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    dest.touch(mode=0o600, exist_ok=False)
    try:
        with closing(sqlite3.connect(dest)) as output:
            source.backup(output)
            output.execute(f"PRAGMA application_id={STAMP}")
            if output.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("整合性エラー")
    except BaseException:
        dest.unlink(missing_ok=True)
        raise


def run(args):
    archive = Path(args.file).expanduser().resolve()
    if args.restore_to:
        dest = Path(args.restore_to).expanduser()
        with closing(sqlite3.connect(archive.as_uri() + "?mode=ro", uri=True)) as source:
            if (source.execute("PRAGMA application_id").fetchone()[0] != STAMP
                    or source.execute("PRAGMA integrity_check").fetchone()[0] != "ok"):
                raise ValueError("KIT のバックアップを指定してください")
            dest.mkdir(mode=0o700, parents=True, exist_ok=False)
            copy(source, dest / "coach.sqlite3")
        print("復元しました。KIT_HOME をこの保存先に設定してください", dest)
    else:
        with connect() as db:
            copy(db, archive)
        print("学習DBを保存しました", archive)
        print("追加教材と実装解答は別途保管してください。個人情報を含むため公開しないでください。")


def register(group):
    p = command(group, "backup", "学習DBを新規保存、または自分のバックアップから復元", run)
    p.add_argument("file")
    p.add_argument("--restore-to", metavar="新規フォルダ")


def export(app):
    from datetime import date
    from tkinter import filedialog, messagebox
    target = filedialog.asksaveasfilename(
        parent=app.root, title="学習記録の新規バックアップ",
        initialfile=f"KIT-{date.today()}.sqlite3", defaultextension=".sqlite3",
        filetypes=[("SQLite", "*.sqlite3")])
    if not target:
        return
    try:
        with connect() as db:
            copy(db, Path(target))
    except FileExistsError:
        messagebox.showwarning("KIT", "同名のファイルがあるため保存しませんでした。別の名前を選んでください。",
                               parent=app.root)
        return
    messagebox.showinfo("KIT", "学習DBを保存しました。個人記録を含むので公開しないでください。"
                        "下書き・提出コード・個人教材は別途保管してください。", parent=app.root)
