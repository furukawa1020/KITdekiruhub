from concurrent.futures import ThreadPoolExecutor

from kit.agent import Request, Session
from kit.bank import bank
from kit.commands.review import schedule
from kit.db import connect
from kit.history import history
from .listening import transcript
from .skills import name, skill
from .voice import speak

ENGLISH = ["words", "grammar", "verb", "form", "link", "phrase",
           "mail", "pair", "reading", "make", "listen", "dict",
           "abstract",
           "scope",
           "compare",
           "condition",
           "refer",
           "action",
           "prepverb", "talk"]
CODE = ["scan", "hash", "prefix", "window", "binary", "stack",
        "greedy", "paths", "dp", "heap", "debug"]


class TopicSession(Session):
    def __init__(self, db, group, prefix=""):
        super().__init__(db, Request(limit=20))
        self.group = group
        self.prefix = prefix

    def choices(self, db):
        rows = history(db)
        dates = schedule(rows)
        pool = [q for q in bank().values() if skill(q.id, q.subject) == self.group
                and q.id.startswith(self.prefix)
                and q.mins <= self.remaining and q.id not in self.tried]

        def order(q):
            kind = 1 if q.id not in dates else 0 if dates[q.id] <= self.day else 2
            return kind, dates.get(q.id, self.day), q.level

        return [(q, name(self.group)) for q in sorted(pool, key=order)]


def start(app, key, prefix=""):
    with connect() as db:
        app.session = TopicSession(db, key, prefix)
    app.next_question()


def show(app, group="english"):
    from kit.desktop import label, frame, button, INK, GREEN, SUB, PALE, PURPLE
    english = group == "english"
    box = app.screen("実装と英語", "英語のトレーニング" if english else "実装のトレーニング", "TRAINING")
    row = frame(box, pady=(6, 12))
    for key, title in (("english", "英語"), ("code", "実装")):
        button(row, title, lambda k=key: show(app, k), INK if group == key else PALE,
               GREEN if group == key else INK)
    if english:
        from .mini import MiniExam
        button(row, "8分の英語模試", lambda: MiniExam(app), PURPLE, "white")
        button(row, "音声4問", lambda: audio(app))
        button(row, "研究の口述", lambda: start(app, "talk", "researchtalk"))
        from . import reader
        button(frame(box, pady=(0, 8)), "根拠付き読解", lambda: reader.show(app), INK, GREEN)
        from . import academic
        button(frame(box, pady=(0, 8)), "研究英語の3問", lambda: academic.menu(app))
        label(box, "弱点をひとつ選んで始めよう。音声は通常とゆっくりの2段階。", 15, SUB)
    else:
        button(row, "15分の実装模試", app.code_exam, PURPLE, "white")
        from .drafts import show as show_drafts
        button(row, "下書き", lambda: show_drafts(app))
        from . import lab
        button(row, "反例を作る", lambda: lab.show(app))
        label(box, "同じ解法を別の問題で試そう。短い時間ならバグ発見から。", 15, SUB)
    from collections import Counter
    counts = Counter(skill(q.id, q.subject) for q in bank().values())
    for i, key in enumerate(ENGLISH if english else CODE):
        if i % 2 == 0:
            row = frame(box, pady=(10, 0))
        btn = button(row, f"{name(key)}　{counts[key]}問", lambda k=key: start(app, k),
                     expand=True, fill="x")
        btn.configure(width=16, anchor="w")
    button(frame(box, pady=16), "両方を練習する", app.train, INK, GREEN)


class Player:
    def __init__(self, app, q, box):
        from kit.desktop import frame, button, label, SUB, INK, GREEN
        self.app = app
        self.session = app.session
        self.text = transcript(q)
        self.plays = 0
        self.running = False
        row = frame(box, pady=(0, 6))
        button(row, "再生", lambda: self.play(False), INK, GREEN)
        button(row, "ゆっくり", lambda: self.play(True))
        self.script_button = button(row, "台本を表示", app.hint)
        self.status = label(box, "台本を表示すると支援ありとして記録します。", 14, SUB, pady=(0, 8))

        self.status.bind("<Destroy>", self.stop)

    def stop(self, event):
        if self.running:
            self.status.after_cancel(self.timer)

    def play(self, slow):
        if self.running:
            return
        self.running = True
        self.status.config(text="再生中…")
        worker = ThreadPoolExecutor(max_workers=1)
        self.job = worker.submit(speak, self.text, slow)
        worker.shutdown(wait=False)
        self.slow = slow
        self.timer = self.status.after(100, self.poll)

    def poll(self):
        if not self.job.done():
            self.timer = self.status.after(100, self.poll)
            return
        self.running = False
        error = self.job.result()
        if error:
            self.status.config(text=error)
            return
        self.plays += 1
        self.session.replays = self.plays
        if self.slow or self.plays > 1:
            self.session.helped = True
            from kit.exam.rounds import Run
            if isinstance(self.session, Run):
                with connect() as db:
                    self.session.mark_hint(db)
        self.status.config(text=f"再生 {self.plays} 回　" +
                           ("支援あり" if self.session.helped else "通常速度・初回"))


class AudioSet(Session):
    def __init__(self, db):
        super().__init__(db, Request(limit=12, focus="english"))
        rows = history(db)
        due = schedule(rows)
        items = bank().values()
        self.order = []

        def rank(q):
            return (0 if due.get(q.id, self.day) < self.day or due.get(q.id) == self.day
                    else 1 if q.id not in due else 2, due.get(q.id, self.day), q.level)

        for _ in range(2):
            for group in ("listen", "dict"):
                choices = [q for q in items if skill(q.id, q.subject) == group
                           and q.subject == "english" and q not in self.order]
                if choices:
                    self.order.append(min(choices, key=rank))

    def choices(self, db):
        return [(q, f"音声練習 {i+1}/{len(self.order)}") for i, q in enumerate(self.order)
                if q.id not in self.tried and q.mins <= self.remaining]


def audio(app):
    with connect() as db:
        app.session = AudioSet(db)
    app.next_question()
