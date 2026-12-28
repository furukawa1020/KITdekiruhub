"""Spoken practice. Only self-ratings and timing are stored, never voice."""
from datetime import date
from time import monotonic

from kit.training.clock import track

from kit.bank import lookup
from kit.db import connect

TRACKS = {
    "research": ("研究面接", ("oral2", "oral1", "oral3", "oral4", "oral7", "oral8")),
    "risk": ("リスク・レジリエンス", ("oral5", "oral6", "oral9", "oral10", "oral11", "oral12", "oral13", "oral14")),
}


def rows(db):
    db.execute("""CREATE TABLE IF NOT EXISTS interview_log(
        id INTEGER PRIMARY KEY, day TEXT, track TEXT, qid TEXT, passed INTEGER,
        follow INTEGER, preparation INTEGER, speech INTEGER, extra INTEGER)""")
    return db.execute("SELECT * FROM interview_log ORDER BY day,id").fetchall()


def show(app):
    from kit.desktop import frame, button, label, SUB, INK, GREEN
    box = app.screen("科目を選ぶ", "模擬面接", "INTERVIEW")
    label(box, "声に出して答え、自分で振り返ります。録音や自動採点は行いません。", 15, SUB)
    for key, (title, _) in TRACKS.items():
        row = frame(box, pady=8)
        button(row, title, lambda k=key: Interview(app, k), INK, GREEN)
        button(row, title + " 3問", lambda k=key: Interview(app, k, count=3))
    button(frame(box, pady=12), "今日の提案へ", app.home)


class Interview:
    def __init__(self, app, track, key=None, count=1):
        self.app, self.track = app, track
        self.title, pool = TRACKS[track]
        self.order = [key] if key else list(pool[:count])
        self.completed = []
        self.next_question()

    def next_question(self):
        self.q = lookup(self.order[len(self.completed)])
        self.finished = False
        self.ask()

    def screen(self, title):
        from kit.desktop import label, SUB
        box = self.app.screen("科目を選ぶ", title, "INTERVIEW    /    " + self.title)
        self.app.busy = True
        if len(self.order) > 1:
            label(box, f"{len(self.completed)+1} / {len(self.order)}問", 15, SUB)
        label(box, self.q.prompt, 21, bold=True, pady=(12, 10))
        return box

    def ask(self):
        from kit.desktop import frame, button, label, SUB, INK, GREEN
        self.started = monotonic()
        box = self.screen("準備する")
        track(label(box, "", 16, bold=True), self.started, 1)
        button(frame(box, pady=8), "回答を始める", self.speak, INK, GREEN)

    def speak(self):
        from kit.desktop import frame, button, label, SUB, INK, GREEN
        self.spoken = monotonic()
        self.prep = int(self.spoken-self.started)
        box = self.screen("質問に答える")
        track(label(box, "", 16, bold=True), self.spoken, self.q.mins)
        label(box, "要点を整理してから声に出してみましょう。", 16, SUB)
        button(frame(box, pady=10), "回答を終える", self.assess, INK, GREEN)

    def assess(self):
        from kit.desktop import frame, button, label, PURPLE
        self.speech = int(monotonic()-self.spoken)
        box = self.screen("自己評価")
        label(box, self.q.answers[1], 17, PURPLE, True, pady=8)
        label(box, self.q.why.split("。")[0], 16)
        row = frame(box, pady=10)
        button(row, "説明できた", lambda: self.rate(True))
        button(row, "要練習", lambda: self.rate(False))

    def rate(self, passed):
        from kit.desktop import frame, label, button, PURPLE
        self.passed = passed
        box = self.screen("追加質問")
        self.extra = monotonic()
        track(label(box, "", 16, bold=True), self.extra, 1)
        follow = self.q.why.split("。")[-1] if passed else "具体例を一つに絞り、誰の何が変わるか説明してください。"
        label(box, follow, 20, PURPLE, True, pady=12)
        button(frame(box, pady=8), "追加回答を終える", self.judge_follow)

    def judge_follow(self):
        from kit.desktop import frame, label, button
        self.extra_seconds = int(monotonic()-self.extra)
        box = self.screen("追加質問の自己評価")
        label(box, "具体例とその理由を説明できましたか？", 17)
        row = frame(box, pady=10)
        button(row, "追加も説明できた", lambda: self.save(True))
        button(row, "追加は要練習", lambda: self.save(False))

    def save(self, follow):
        if self.finished:
            return
        with connect() as db:
            rows(db)
            db.execute("""INSERT INTO interview_log(day,track,qid,passed,follow,preparation,speech,extra)
                          VALUES (?,?,?,?,?,?,?,?)""",
                       (str(date.today()), self.track, self.q.id, self.passed, follow,
                        self.prep, self.speech, self.extra_seconds))
        self.follow = follow
        self.finished = True
        self.completed.append((self.q, self.passed, follow))
        if len(self.completed) < len(self.order):
            self.next_question()
        else:
            self.results()

    def results(self):
        from kit.desktop import frame, button, label
        box = self.app.screen("学習記録", "面接の振り返り", "INTERVIEW")
        if len(self.order) > 1:
            main = sum(passed for _, passed, _ in self.completed)
            extra = sum(ok for _, _, ok in self.completed)
            label(box, f"説明できた数　主質問 {main}/{len(self.order)}　追加質問 {extra}/{len(self.order)}",
                  18, bold=True)
            for q, passed, follow in self.completed:
                label(box, q.prompt, 16, bold=True, pady=(12, 4))
                label(box, f"主質問 {'○' if passed else '×'}　追加質問 {'○' if follow else '×'}", 16)
            button(frame(box, pady=10), "模擬面接に戻る", lambda: show(self.app))
            return
        label(box, f"準備 {self.prep}秒　回答 {self.speech}秒　追加 {self.extra_seconds}秒", 16, pady=8)
        label(box, "自己評価　" + ("説明できた" if self.passed else "要練習"), 17, bold=True)
        label(box, "追加質問　" + ("説明できた" if self.follow else "要練習"), 17)
        button(frame(box, pady=10), "模擬面接に戻る", lambda: show(self.app))
