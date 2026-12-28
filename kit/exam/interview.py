"""Spoken practice. Only self-ratings and timing are stored, never voice."""
from datetime import date
from time import monotonic

from kit.training.clock import track
from kit.commands.research import QUESTIONS, draft
from kit.bank import lookup
from kit.db import connect

ENGLISH = (
    ("why", "Can you describe one person who faces this problem?"),
    ("gap", "What can your approach do that the closest alternative cannot?"),
    ("metric", "What result would count as a meaningful improvement?"),
    ("limit", "How would you test the method in another setting?"),
    ("method", "Which part of the procedure is hardest to reproduce?"),
    ("question", "What alternative explanation would you investigate first?"),
    ("ethics", "What can participants do if they change their minds?"),
    ("fit", "What would you contribute in your first six months?"),
)

TRACKS = {
    "english": ("英語の研究面接", tuple(f"researchtalk{i}" for i in range(1, len(ENGLISH)+1))),
    "research": ("研究面接", ("oral2", "oral1", "oral3", "oral4", "oral7", "oral8")),
    "risk": ("リスク・レジリエンス", ("oral5", "oral6", "oral9", "oral10", "oral11", "oral12", "oral13", "oral14")),
}


def related_note(db, key):
    from kit.commands.oral import FIELDS
    if key.startswith("researchtalk"):
        field = ENGLISH[int(key.removeprefix("researchtalk"))-1][0]
    else:
        field = FIELDS[int(key.removeprefix("oral"))-1]
    return draft(db, "default").get(field)


def rows(db):
    db.execute("""CREATE TABLE IF NOT EXISTS interview_log(
        id INTEGER PRIMARY KEY, day TEXT, track TEXT, qid TEXT, passed INTEGER,
        follow INTEGER, preparation INTEGER, speech INTEGER, extra INTEGER)""")
    return db.execute("SELECT * FROM interview_log ORDER BY day,id").fetchall()


def order(db, group, day):
    latest = {r["qid"]: r for r in rows(db) if r["track"] == group and r["day"] <= str(day)}

    def rank(key):
        r = latest.get(key)
        if r is None:
            return 1, "", 0
        if r["day"] == str(day):
            return 3, r["day"], r["id"]
        return (2 if r["passed"] and r["follow"] else 0), r["day"], r["id"]

    return sorted(TRACKS[group][1], key=rank)


def show(app):
    from kit.desktop import frame, button, label, SUB, INK, GREEN
    box = app.screen("科目を選ぶ", "模擬面接", "INTERVIEW")
    label(box, "声に出して答え、自分で振り返ります。録音や自動採点は行いません。", 15, SUB)
    label(box, "左は1問、右は3問です。前日までの要練習の問いから優先します。", 15, SUB, pady=6)
    for key, (title, _) in TRACKS.items():
        row = frame(box, pady=8)
        button(row, title, lambda k=key: Interview(app, k), INK, GREEN)
        button(row, title + " 3問", lambda k=key: Interview(app, k, count=3))
    row = frame(box, pady=6)
    button(row, "研究計画メモ", lambda: notes(app))
    button(row, "面接の記録", lambda: log(app))
    button(frame(box, pady=12), "今日の提案へ", app.home)


class Interview:
    def __init__(self, app, track, key=None, count=1):
        self.app, self.track = app, track
        self.title = TRACKS[track][0]
        with connect() as db:
            self.order = [key] if key else order(db, track, date.today())[:count]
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
        with connect() as db:
            note = related_note(db, self.q.id)
        if note:
            label(box, "研究計画メモ", 15, PURPLE, True, pady=(12, 4))
            label(box, note, 16)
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
        if self.track == "english":
            _, deep = ENGLISH[int(self.q.id.removeprefix("researchtalk"))-1]
            follow = deep if passed else "Can you explain that again using one concrete example?"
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


def notes(app):
    from kit.desktop import frame, button, label, PURPLE, SUB
    with connect() as db:
        entries = draft(db, "default")
    box = app.screen("科目を選ぶ", "研究計画メモ", "INTERVIEW")
    label(box, "標準の研究計画（default）を編集します。メモはこの端末に保存します。", 15, SUB)
    button(frame(box, pady=8), "模擬面接に戻る", lambda: show(app))
    for key, question in QUESTIONS.items():
        button(frame(box, pady=(8, 0)), question, lambda k=key: edit(app, k)).configure(
            wraplength=415, justify="left")
        label(box, entries.get(key, "未記入"), 15, PURPLE, pady=4)


def edit(app, key):
    import tkinter as tk
    from kit.desktop import frame, button, label, face, SUB, GREEN, INK
    box = app.screen("科目を選ぶ", "メモを編集", "INTERVIEW")
    app.busy = True
    label(box, QUESTIONS[key], 18, bold=True, pady=8)
    field = tk.Text(box, wrap="char", height=7, width=32, font=face(17), undo=True)
    field.pack(fill="x")
    with connect() as db:
        field.insert("1.0", draft(db, "default").get(key, ""))
    field.focus_set()
    note = label(box, "空欄のまま保存しても元の内容は消えません。", 15, SUB, pady=6)

    def save():
        body = field.get("1.0", "end-1c").strip()
        if not body:
            note.config(text="メモを入力してください。")
            return
        with connect() as db:
            db.execute("INSERT OR REPLACE INTO drafts(name,field,body) VALUES(?,?,?)",
                       ("default", key, body))
        notes(app)

    row = frame(box, pady=10)
    button(row, "メモを保存", save, INK, GREEN)
    button(row, "変更をやめる", lambda: notes(app))


def log(app):
    from kit.desktop import frame, button, label, SUB, PURPLE, rule
    with connect() as db:
        attempts = rows(db)
    box = app.screen("学習記録", "面接の記録", "INTERVIEW")
    button(frame(box, pady=8), "模擬面接に戻る", lambda: show(app))
    if not attempts:
        label(box, "主質問と追加質問に答えると、自己評価と時間が残ります。", 15, SUB)
    stamp = None
    for r in reversed(attempts):
        if stamp != r["day"]:
            stamp = r["day"]
            rule(box)
            label(box, stamp, 18, PURPLE, True)
        q = lookup(r["qid"])
        label(box, f"{TRACKS[r['track']][0]}　{q.prompt}", 16, bold=True, pady=(12, 5))
        label(box, f"準備 {r['preparation']}秒　主質問 {r['speech']}秒 {'○' if r['passed'] else '×'}　"
                   f"追加 {r['extra']}秒 {'○' if r['follow'] else '×'}", 15, SUB)
        button(frame(box, pady=3), "この問いに再挑戦",
               lambda row=r: Interview(app, row["track"], key=row["qid"]))
