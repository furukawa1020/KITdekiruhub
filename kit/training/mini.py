"""A short, timed English set with delayed explanations."""
from time import monotonic
from datetime import date

from kit.bank import bank
from kit.db import connect
from kit.grading import grade
from kit.history import history, record
from .skills import skill, name
from .clock import display


class Paper:
    groups = ("words", "form", "link", "verb", "phrase", "mail", "reading", "pair")

    def __init__(self, db, *, now=monotonic, seconds=480):
        self.clock = now
        self.duration = seconds
        latest = {r["qid"]: r["id"] for r in history(db)}
        from .exposure import displays
        viewed = displays(db)
        questions = bank().values()
        self.items = [min((q for q in questions if skill(q.id, q.subject) == group
                           and q.subject == "english" and q.answers[0] != "@self"),
                          key=lambda q: (q.id in latest or q.id in viewed, latest.get(q.id, 0))) for group in self.groups]
        self.responses = []
        self.started = self.opened = now()
        self.saved = False

    def left(self):
        return self.duration - (self.clock()-self.started)

    def answer(self, raw):
        tick = self.clock()
        if self.saved or len(self.responses) >= len(self.items) or tick-self.started >= self.duration:
            return False
        self.responses.append((raw.strip(), tick-self.opened))
        self.opened = tick
        return True

    def finish(self, db):
        if self.saved:
            raise ValueError("採点済みです。")
        self.saved = True
        self.results = []
        for i, q in enumerate(self.items):
            if i < len(self.responses):
                raw, elapsed = self.responses[i]
                passed = grade(q, raw)
                record(db, q, passed, seconds=elapsed, mode="exam/english")
            else:
                raw, passed = "", False
            self.results.append((q, raw, passed))
        total = sum(ok for _, _, ok in self.results)
        db.execute("""CREATE TABLE IF NOT EXISTS english_exams(
            id INTEGER PRIMARY KEY, day TEXT, score INTEGER, submitted INTEGER, seconds INTEGER)""")
        db.execute("INSERT INTO english_exams(day,score,submitted,seconds) VALUES(?,?,?,?)",
                   (str(date.today()), total, len(self.responses), min(self.duration, int(self.clock()-self.started))))
        return total


class MiniExam:
    def __init__(self, app):
        self.app = app
        with connect() as db:
            self.paper = Paper(db)
        self.show()

    def show(self):
        from kit.desktop import label, frame, entry, button, PURPLE, SUB, INK, GREEN
        i = len(self.paper.responses)
        if i == len(self.paper.items) or self.paper.left() <= 0:
            return self.finish()
        q = self.paper.items[i]
        from .exposure import opened
        with connect() as db:
            opened(db, q, date.today())
        box = self.app.screen("実装と英語", f"英語ミニ模試　{i+1} / 8", "8 MIN    /    ENGLISH")
        self.app.busy = True
        self.timer = label(box, "", 18, PURPLE, True)
        label(box, q.prompt, 21, bold=True, pady=20)
        row = frame(box)
        self.field = entry(row, fill="x", expand=True, padx=(0, 10))
        self.field.focus_set()
        self.field.bind("<Return>", lambda e: self.submit())
        button(row, "次へ" if i < 7 else "採点する", self.submit, INK, GREEN)
        label(box, "空欄で次へ進むと誤答です。全問を終えるか時間切れになると解説が出ます。", 14, SUB, pady=14)
        button(frame(box), "ここで採点", self.finish)
        self.timer.bind("<Destroy>", self.stop)
        self.tick()

    def tick(self):
        if not self.timer.winfo_exists() or self.paper.saved:
            return
        left = self.paper.left()
        if left <= 0:
            self.finish()
        else:
            self.timer.config(text=display(left))
            self.timer.job = self.timer.after(300, self.tick)

    def stop(self, event):
        if hasattr(event.widget, "job"):
            event.widget.after_cancel(event.widget.job)

    def submit(self):
        self.paper.answer(self.field.get())
        self.show()

    def finish(self):
        from kit.desktop import label, frame, button, PURPLE, SUB, rule
        with connect() as db:
            score = self.paper.finish(db)
        box = self.app.screen("実装と英語", f"英語ミニ模試　{score} / 8", "RESULT")
        label(box, f"提出 {len(self.paper.responses)}問。未提出は模試のみ0点、学習履歴の初見判定は保留。", 15, SUB)
        button(frame(box, pady=12), "学習記録を見る", self.app.progress)
        for i, (q, raw, ok) in enumerate(self.paper.results):
            rule(box)
            if i >= len(self.paper.responses):
                label(box, "未提出　" + name(skill(q.id, q.subject)), 15, SUB, True)
                label(box, "次の練習まで正答を伏せておきます。", 15, SUB, pady=5)
                button(frame(box), "この問題を練習する",
                       lambda item=q: self.app.single(item, "英語模試の未提出問題"))
                continue
            label(box, ("正解" if ok else "復習") + "　" + name(skill(q.id, q.subject)), 15, PURPLE, True)
            label(box, q.prompt, 16, bold=True, pady=5)
            label(box, f"回答　{raw or '未回答'}　　　正答　{q.answers[0]}")
            label(box, q.why, 15, SUB, pady=5)
            if not ok:
                caption = "この問題を解き直す" if raw else "この問題を練習する"
                button(frame(box), caption, lambda item=q: self.app.single(item, "英語模試の復習"))
