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
from kit.training import drafts

from kit.commands.codebook import CASES
from kit.commands.judge import check, execute, mismatch
from kit.db import home, connect


def evaluate(key, source, sample=False, blind=False):
    with TemporaryDirectory() as folder:
        program = Path(folder) / "submission.py"
        program.write_text(source, encoding="utf-8")
        cases = CASES[key][:1] if sample else CASES[key]
        for index, (stdin, expected) in enumerate(cases, 1):
            message = check(program, stdin, expected)
            if message:
                return f"ケース {index}  {message}\n入力例\n{stdin}\n{advice(message)}"
    if blind and not sample:
        from kit.training.stress import run
        message, failed = run(key, source)
        if failed:
            return message
    return None


def experiment(source, data, expected=None):
    with TemporaryDirectory() as folder:
        program = Path(folder) / "scratch.py"
        program.write_text(source, encoding="utf-8")
        ok, result = execute(program, data)
        if not ok:
            return result
        if expected is not None and expected.strip():
            if result == expected.strip():
                return "予想と一致　" + result
            return f"予想と不一致　{mismatch(expected.strip(), result)}　期待 {expected.strip()!r} / 実際 {result!r}"
        return "出力　" + (result or "（空）")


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
        blank = "# Python  /  Read stdin and print the answer\n"
        self.code.insert("1.0", blank if self.session.exam else app.drafts.get(q.id, blank))
        self.code.bind("<<Modified>>", self.changed)
        self.code.edit_modified(False)
        if not self.session.exam and drafts.read(q.id) is not None:
            button(frame(box, pady=4), "前回の下書きを開く", self.restore)
        self.code.focus_set()
        row = frame(box, pady=10)
        self.run_button = button(row, "保存して採点", self.run, INK, GREEN)
        button(row, "入力例で試す", lambda: self.run("sample"))
        if not self.session.exam:
            button(row, "下書きを保存", self.save)
        button(row, "自分の入力", self.custom_input)
        if not self.session.exam:
            self.tools = frame(box, pady=(0, 6))
            button(self.tools, "追試 5件", lambda: self.run("stress"))
        self.result = label(box, "自分で書いたコードだけを実行してください。", 14, PURPLE)

    def copy_example(self):
        if self.session.exam or not self.example:
            return
        if hasattr(self, "stdin") and not messagebox.askokcancel(
                "反例", "現在の入力と期待出力を追試の例で置き換えますか？", parent=self.app.root):
            return
        self.custom_input()
        for field, value in zip((self.stdin, self.expected), self.example):
            field.delete("1.0", "end")
            field.insert("1.0", value)
        self.result.config(text="追試の入力を移しました。「反例を保存」で次回も試せます。")

    def custom_input(self):
        from kit.desktop import frame, button, label
        if hasattr(self, "stdin"):
            self.stdin.focus_set()
            return
        panel = frame(self.box, pady=5)
        label(panel, "標準入力（改行可）。この実行は採点しません。", 14)
        self.stdin = tk.Text(panel, height=3, width=36, font=("Consolas", -15))
        self.stdin.pack(fill="x")
        self.stdin.insert("1.0", CASES[self.q.id][0][0])
        label(panel, "期待する出力（空欄なら実行のみ）", 14)
        self.expected = tk.Text(panel, height=2, width=36, font=("Consolas", -15))
        self.expected.pack(fill="x")
        actions = frame(panel, pady=6)
        button(actions, "入力を試す", lambda: self.run("custom"))
        if not self.session.exam:
            from kit.training.examples import remember, forget, list_saved
            button(actions, "反例を保存", lambda: remember(self))
            button(actions, "一括テスト", lambda: self.run("batch"))
            button(actions, "この入力を削除", lambda: forget(self))
            self.casebox = frame(panel)
            list_saved(self)
        self.stdin.focus_set()

    def indent(self, event):
        self.code.insert("insert", "    ")
        return "break"

    def changed(self, event):
        if self.code.edit_modified():
            if not self.session.exam:
                self.app.drafts[self.q.id] = self.code.get("1.0", "end-1c")
            self.code.edit_modified(False)

    def restore(self):
        source = drafts.read(self.q.id)
        if source is not None and messagebox.askokcancel(
                "下書き", "今の編集内容を保存済みの下書きで置き換えますか？", parent=self.app.root):
            self.code.delete("1.0", "end")
            self.code.insert("1.0", source)
            self.session.helped = True
            from kit.exam.rounds import Run
            if isinstance(self.session, Run):
                with connect() as db:
                    self.session.mark_hint(db)
            self.result.config(text="復元しました。自動実行はしません。")

    def save(self):
        source = self.code.get("1.0", "end-1c")
        if not source.strip():
            raise ValueError("解答を入力してください。")
        if not self.session.exam:
            drafts.write(self.q.id, source)
        folder = home() / "solutions"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = folder / f"{self.q.id}-{uuid4().hex[:12]}.py"
        with path.open("x", encoding="utf-8") as f:
            f.write(source)
        self.result.config(text=f"保存先　{path}")
        return source

    def run(self, action="submit"):
        if self.running or (action == "stress" and self.session.exam):
            return
        if action == "batch":
            if self.session.exam:
                return
            from kit.training.examples import cases, replay
            with connect() as db:
                tests = cases(db, self.q.id)
            if not tests:
                self.result.config(text="先に入力と期待出力を保存してください。")
                return
        if not messagebox.askokcancel("KIT ｜ 自作コードを実行します",
                "表示中のコードを端末の権限で実行します。隔離環境ではありません。\n"
                "内容を確認した自分の解答ですか？", parent=self.app.root):
            return
        self.action = action
        if action == "submit" and self.session.exam:
            self.session.submitted = monotonic()
        source = self.save() if action == "submit" else self.code.get("1.0", "end-1c")
        self.running = True
        self.code.configure(state="disabled")
        self.run_button.configure(state="disabled")
        self.result.config(text="採点中… この画面でお待ちください。")
        executor = ThreadPoolExecutor(max_workers=1)
        if action == "stress":
            from kit.training.stress import run
            self.future = executor.submit(run, self.q.id, source)
        elif action == "batch":
            self.future = executor.submit(replay, source, tests)
        elif action == "custom":
            self.future = executor.submit(experiment, source, self.stdin.get("1.0", "end-1c"),
                                          self.expected.get("1.0", "end-1c"))
        else:
            self.future = executor.submit(evaluate, self.q.id, source, action == "sample",
                                          getattr(self.session, "blind", False))
        executor.shutdown(wait=False)
        self.box.bind("<Destroy>", self.stop_poll)
        self.poll = self.app.root.after(80, self.done)

    def stop_poll(self, event):
        if self.running:
            self.app.root.after_cancel(self.poll)

    def done(self):
        if not self.box.winfo_exists() or self.session.current is not self.q:
            return
        if not self.future.done():
            self.poll = self.app.root.after(80, self.done)
            return
        self.running = False
        self.code.configure(state="normal")
        self.run_button.configure(state="normal")
        error = self.future.result()
        if self.action == "stress":
            message, self.example = error
            if hasattr(self, "capture"):
                self.capture.destroy()
            if self.example:
                from kit.desktop import button
                self.capture = button(self.tools, "失敗例を入力欄へ", self.copy_example)
                self.session.helped = True
                from kit.exam.rounds import Run
                if isinstance(self.session, Run):
                    with connect() as db:
                        self.session.mark_hint(db)
            self.result.config(text=message)
            return
        if self.action in ("custom", "batch"):
            self.result.config(text=error)
            return
        if self.action == "sample":
            self.result.config(text=error or "入力例を通過しました。本提出はまだです。")
            return
        if self.session.exam:
            self.session.exam_error = error
            return self.finish(not error)
        from kit.exam.rounds import Run
        if error and isinstance(self.session, Run):
            self.session.exam_error = error
            return self.finish(False)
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
            from kit.exam.rounds import Run
            if isinstance(self.session, Run):
                with connect() as db:
                    self.session.mark_hint(db)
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
                s.elapsed = monotonic() - s.opened
                s.current = None
                s.attempt = self.failure_id
                s.finished.add(s.attempt)
                s.total += 1
                s.estimated += self.q.mins
                ok, when = False, schedule(history(db))[self.q.id]
            else:
                mode = "exam/code" if self.session.exam else "desktop/judge"
                if getattr(self.session, "blind", False):
                    mode = "blind/code"
                ok, when = self.session.finish(db, rating=passed, mode=mode)
        self.app.feedback(self.q, ok, when)
