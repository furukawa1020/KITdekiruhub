"""Submit only the source the user can see and has explicitly approved."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import messagebox
from uuid import uuid4
from time import monotonic

from kit.training.debug import advice
from kit.history import record

from kit.commands.codebook import CASES
from kit.commands.judge import check
from kit.db import home, connect


def evaluate(key, source, sample=False):
    with TemporaryDirectory() as folder:
        program = Path(folder) / "submission.py"
        program.write_text(source, encoding="utf-8")
        cases = CASES[key][:1] if sample else CASES[key]
        for index, (stdin, expected) in enumerate(cases, 1):
            message = check(program, stdin, expected)
            if message:
                return f"ケース {index}  {message}\n入力例\n{stdin}\n{advice(message)}"
    return None


class Editor:
    def __init__(self, app, q):
        from kit.desktop import frame, label, button, SUB, INK, GREEN, PURPLE
        self.app = app
        self.session = app.session
        self.q = q
        self.box = box = frame(app.actions)
        self.running = False
        self.failure_id = None
        stdin, output = CASES[q.id][0]
        label(box, f"入力例　{stdin}　　　出力例　{output}", 15, SUB, pady=(0, 6))
        self.code = tk.Text(box, height=9, width=30, font=("Consolas", -16),
                            insertbackground=GREEN, foreground="white", bg=INK,
                            relief="flat", undo=True, padx=14, pady=12, wrap="none")
        self.code.pack(fill="x")
        self.code.bind("<Tab>", self.indent)
        self.code.insert("1.0", app.drafts.get(q.id, "# Python  /  Read stdin and print the answer\n"))
        self.code.bind("<<Modified>>", self.changed)
        self.code.edit_modified(False)
        self.code.focus_set()
        row = frame(box, pady=10)
        self.run_button = button(row, "保存して採点", self.run, INK, GREEN)
        button(row, "入力例で試す", lambda: self.run("sample"))
        button(row, "下書きを保存", self.save)
        self.result = label(box, "自分で書いたコードだけを実行してください。", 14, PURPLE)

    def indent(self, event):
        self.code.insert("insert", "    ")
        return "break"

    def changed(self, event):
        if self.code.edit_modified():
            self.app.drafts[self.q.id] = self.code.get("1.0", "end-1c")
            self.code.edit_modified(False)

    def save(self):
        source = self.code.get("1.0", "end-1c")
        if not source.strip():
            raise ValueError("解答を入力してください。")
        folder = home() / "solutions"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = folder / f"{self.q.id}-{uuid4().hex[:12]}.py"
        with path.open("x", encoding="utf-8") as f:
            f.write(source)
        self.result.config(text=f"保存先　{path}")
        return source

    def run(self, action="submit"):
        if self.running:
            return
        if not messagebox.askokcancel("KIT ｜ 自作コードを実行します",
                "表示中のコードを端末の権限で実行します。隔離環境ではありません。\n"
                "内容を確認した自分の解答ですか？", parent=self.app.root):
            return
        self.action = action
        source = self.save() if action == "submit" else self.code.get("1.0", "end-1c")
        self.running = True
        self.code.configure(state="disabled")
        self.run_button.configure(state="disabled")
        self.result.config(text="採点中… この画面でお待ちください。")
        executor = ThreadPoolExecutor(max_workers=1)
        self.future = executor.submit(evaluate, self.q.id, source, action == "sample")
        executor.shutdown(wait=False)
        self.app.root.after(80, self.done)

    def done(self):
        if not self.box.winfo_exists() or self.session.current is not self.q:
            return
        if not self.future.done():
            self.app.root.after(80, self.done)
            return
        self.running = False
        self.code.configure(state="normal")
        self.run_button.configure(state="normal")
        error = self.future.result()
        if self.action == "sample":
            self.result.config(text=error or "入力例を通過しました。本提出はまだです。")
            return
        if error:
            self.result.config(text=error + "\n修正して再提出するか、復習に回せます。")
            if self.failure_id is None:
                with connect() as db:
                    s = self.session
                    self.failure_id = record(db, self.q, False, s.helped, monotonic()-s.started,
                                             "desktop/failed", s.day)
                    from kit.training.confidence import save
                    save(db, self.failure_id, s.confidence)
                    s.started = monotonic()
            self.session.helped = True
            if not hasattr(self, "retry"):
                from kit.desktop import button, frame
                self.retry = button(frame(self.box), "復習に回す", lambda: self.finish(False))
        else:
            self.finish(True)

    def finish(self, passed):
        if self.running:
            return
        with connect() as db:
            if not passed and self.failure_id:
                from kit.commands.review import schedule
                from kit.history import history
                s = self.session
                s.current = None
                s.attempt = self.failure_id
                s.total += 1
                s.estimated += self.q.mins
                ok, when = False, schedule(history(db))[self.q.id]
            else:
                ok, when = self.session.finish(db, rating=passed, mode="desktop/judge")
        self.app.feedback(self.q, ok, when)
