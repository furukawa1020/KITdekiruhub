"""Practice under a single clock. No hints or solutions before hand-in."""
from datetime import date
from time import monotonic
import tkinter as tk

from kit.commands.subjects import SUBJECTS
from kit.db import connect
from kit.grading import grade
from kit.history import history, insert_attempt
from kit.training.clock import display
from . import TOPICS, parse, question, worked
from .plan import fresh

FORMATS = {
    "risk": ("リスク評価", 12, ("risk",)*3),
    "info": ("情報基礎", 15, ("logic", "trace", "algo", "systems")),
    "math": ("数学", 15, ("linear", "analysis", "prob")),
}


TITLES = {key:fmt[0] for key,fmt in FORMATS.items()}
TITLES["custom"] = "オリジナル"
TITLES["retry"] = "失点の再受験"


def views(db):
    db.execute("""CREATE TABLE IF NOT EXISTS numeric_views(
        qid TEXT PRIMARY KEY, day TEXT NOT NULL)""")
    return db.execute("SELECT * FROM numeric_views ORDER BY day, rowid").fetchall()


def mark(db, items):
    views(db)
    db.executemany("INSERT OR REPLACE INTO numeric_views VALUES (?,?)",
                   [(q.id, str(date.today())) for q in items])


def select(db, kind):
    from collections import Counter
    from kit.history import independent
    from .plan import attempts
    today = date.today()
    rows = attempts(history(db), today)
    presented = views(db)
    seen = {r["qid"] for r in rows+presented}
    counts = Counter(parse(qid)[0] for qid in seen)
    latest = {parse(r["qid"])[0]: r for r in rows}
    last_view = {parse(r["qid"])[0]: r["day"] for r in presented}

    def rank(key):
        r = latest.get(key)
        retry = r is not None and not independent(r) and r["day"] < str(today)
        return last_view.get(key) == str(today), not retry, counts[key], last_view.get(key, "")

    result = []
    for index, subject in enumerate(FORMATS[kind][2]):
        keys = [k for k, t in TOPICS.items() if t.subject == subject]
        if kind == "risk":
            keys = keys[index:index+1]
        for key in sorted(keys, key=rank):
            q = fresh(key, rows+presented)
            if q:
                result.append(q)
                break
        else:
            result.append(question(f"v-x-{min(keys, key=rank)}-0"))
    return result


def exams(db):
    db.execute("""CREATE TABLE IF NOT EXISTS numeric_exams(
        id INTEGER PRIMARY KEY, day TEXT, kind TEXT, score INTEGER, total INTEGER,
        submitted INTEGER, seconds INTEGER)""")
    db.execute("""CREATE TABLE IF NOT EXISTS exam_settings(
        exam_id INTEGER PRIMARY KEY REFERENCES numeric_exams(id),
        topics TEXT, minutes INTEGER)""")
    return db.execute("""SELECT e.*,s.topics,s.minutes FROM numeric_exams e
        LEFT JOIN exam_settings s ON e.id=s.exam_id ORDER BY e.id""").fetchall()


def questions(db,exam_id):
    db.execute("""CREATE TABLE IF NOT EXISTS numeric_exam_items(
        exam_id INTEGER REFERENCES numeric_exams(id), idx INTEGER, qid TEXT NOT NULL,
        correct INTEGER, PRIMARY KEY(exam_id,idx))""")
    if "seconds" not in {r[1] for r in db.execute("PRAGMA table_info(numeric_exam_items)")}:
        db.execute("ALTER TABLE numeric_exam_items ADD COLUMN seconds INTEGER")
    return db.execute("SELECT * FROM numeric_exam_items WHERE exam_id=? ORDER BY idx",(exam_id,)).fetchall()


class Sheet:
    def __init__(self, db, kind, now=monotonic, *, keys=(), limit=None, repeat=()):
        self.kind, self.clock = kind, now
        self.title = TITLES[kind]
        if kind == "retry":
            if not 1 <= len(repeat) <= 8 or len(set(repeat)) != len(repeat):
                raise ValueError("再受験する問題を確認してください。")
            self.items = [question(qid) for qid in repeat]
            minutes = sum(q.mins for q in self.items)
        elif kind == "custom":
            from .builder import choose, duration
            minutes = duration(keys)
            if limit is not None:
                if type(limit) is not int or not 1<=limit<=120:
                    raise ValueError("制限時間は1〜120分です。")
                minutes = limit
            self.items = choose(db,keys)
        else:
            minutes = FORMATS[kind][1]
            self.items = select(db,kind)
        self.limit = minutes*60
        self.answers = [""]*len(self.items)
        self.index = 0
        self.flags = set()
        self.closed = False
        self.started = self.entered = now()
        self.times = [0.0]*len(self.items)

    def account(self):
        stamp = min(self.clock(), self.started+self.limit)
        self.times[self.index] += max(0, stamp-self.entered)
        self.entered = stamp

    def left(self):
        return self.limit-(self.clock()-self.started)

    def edit(self, text):
        if not self.closed and self.left() > 0:
            self.answers[self.index] = text

    def finish(self):
        if self.closed:
            raise ValueError("この模試は採点済みです。")
        self.account()
        self.results = [grade(q, raw) if raw.strip() else None
                        for q, raw in zip(self.items, self.answers)]
        self.score = self.results.count(True)
        today = date.today()
        with connect() as db:
            history(db)
            exams(db)
            mark(db, self.items)
            result = db.execute("""INSERT INTO numeric_exams(day,kind,score,total,submitted,seconds)
                          VALUES(?,?,?,?,?,?)""",
                       (str(today), self.kind, self.score, len(self.items),
                        len(self.items)-self.results.count(None), int(sum(self.times))))
            self.exam_id = result.lastrowid
            topics = " ".join(sorted(parse(q.id)[0] for q in self.items))
            db.execute("INSERT INTO exam_settings(exam_id,topics,minutes) VALUES(?,?,?)",
                       (self.exam_id,topics,self.limit//60))
            questions(db,self.exam_id)
            db.executemany("INSERT INTO numeric_exam_items(exam_id,idx,qid,correct,seconds) VALUES(?,?,?,?,?)",
                           [(self.exam_id,i,q.id,status,int(self.times[i-1]))
                            for i,(q,status) in enumerate(zip(self.items,self.results),1)])
            for q, status, seconds in zip(self.items, self.results, self.times):
                if status is not None:
                    insert_attempt(db, q, status, False, seconds, "exam/numeric/"+self.kind, today)
            from .after_exam import remember
            remember(db,self.exam_id)
        self.closed = True
        return self.score


def menu(app):
    from kit.desktop import button, frame, label, SUB, GREEN, INK
    from . import panel
    box = app.screen("科目を選ぶ", "院試ミニ模試", "TIMED PRACTICE")
    label(box, "練習用の独自問題です。紙と筆記具を用意してから始めます。", 16, SUB)
    label(box, "整数・小数・分数で解答。提出すると全問を一括採点します。空欄は0点です。", 15, SUB, pady=5)
    label(box, "時間切れで自動提出します。途中で別画面に移ると未提出の解答は失われます。", 15, SUB)
    from .builder import Builder
    button(frame(box, pady=10), "テーマを選んで模試を作る", lambda: Builder(app))
    for key, (title, minutes, subjects) in FORMATS.items():
        row = frame(box, pady=(15, 3))
        button(row, f"{title}　{minutes}分・{len(subjects)}問", lambda k=key: Exam(app, k), INK, GREEN)
        topics = ["損失", "復旧", "冗長系"] if key == "risk" else [SUBJECTS[s] for s in subjects]
        label(box, "　".join(topics), 15, SUB)
    row = frame(box, pady=14)
    button(row, "模試の成績を見る", lambda: progress(app))
    button(row, "数値演習に戻る", lambda: panel.show(app))


class Exam:
    def __init__(self, app, kind, now=monotonic, *, keys=(), limit=None, repeat=()):
        self.app = app
        with connect() as db:
            self.sheet = Sheet(db, kind, now, keys=keys, limit=limit, repeat=repeat)
        self.show()

    def show(self):
        from kit.desktop import button, entry, frame, label, SUB, INK, GREEN
        s = self.sheet
        if s.left() <= 0:
            return self.finish()
        i = s.index
        q = s.items[i]
        with connect() as db:
            mark(db, [q])
        box = self.app.screen("科目を選ぶ", f"{s.title}　{i+1} / {len(s.items)} 問", "TIMED PRACTICE")
        self.app.busy = True
        label(box, f"{SUBJECTS[q.subject]}　全体で {s.limit//60} 分", 16, SUB)
        timer = label(box, "", 17, bold=True)
        label(box, q.prompt, 20, bold=True, pady=12)
        row = frame(box)
        self.value = tk.StringVar(self.app.root, value=s.answers[i])
        self.field = entry(row, fill="x", expand=True)
        self.field.configure(textvariable=self.value)
        filled = label(box, "", 15, SUB, pady=6)

        def changed(*_):
            s.edit(self.value.get())
            count = sum(bool(x.strip()) for x in s.answers)
            filled.config(text=f"解答済み {count} / {len(s.items)} 問")

        # A Tcl variable trace can outlive its Entry and retain the entire sheet.
        value = self.value
        token = value.trace_add("write", changed)
        self.field.bind("<Destroy>", lambda event: value.trace_remove("write", token))
        changed()
        self.field.focus_set()
        row = frame(box, pady=12)
        if i:
            button(row, "前の設問", lambda: self.goto(i-1))
        if i+1 < len(s.items):
            button(row, "次の設問", lambda: self.goto(i+1), INK, GREEN)
        button(row, "全問を提出", self.finish)
        for index in range(len(s.items)):
            if index%4 == 0:
                nav = frame(box, pady=5)
            prefix = "★" if index in s.flags else ""
            button(nav, f"{prefix}問{index+1}", lambda j=index: self.goto(j))
        title = "見直しを解除" if i in s.flags else "見直しに追加"
        button(frame(box, pady=4), title, self.flag)
        timer.bind("<Destroy>", lambda event: self.stop(timer))
        self.tick(timer)

    def flag(self):
        s = self.sheet
        if not s.closed and s.left() > 0:
            s.flags.symmetric_difference_update({s.index})
            self.show()

    def stop(self, timer):
        if getattr(timer, "job", None):
            timer.after_cancel(timer.job)
            timer.job = None

    def tick(self, timer):
        if self.sheet.closed or not timer.winfo_exists():
            return
        left = self.sheet.left()
        if left <= 0:
            self.finish()
            return
        timer.configure(text=display(left))
        timer.job = timer.after(250, self.tick, timer)

    def goto(self, index):
        self.sheet.account()
        self.sheet.index = index
        self.show()

    def finish(self):
        from kit.desktop import button, frame, label, rule, SUB, PURPLE
        s = self.sheet
        if s.closed:
            return
        score = s.finish()
        box = self.app.screen("学習記録", f"{s.title}　{score} / {len(s.items)} 問正解", "RESULTS")
        label(box, f"未提出 {s.results.count(None)}問", 16, SUB)
        label(box, "解答した問題を復習予定に反映しました。未提出は模試の得点にだけ含めます。", 15, SUB)
        row = frame(box, pady=10)
        button(row, "模試一覧へ", lambda: menu(self.app))
        button(row, "模試の成績を見る", lambda: progress(self.app, s.kind))
        from .after_exam import offer
        offer(self.app,box)
        repeat_button(self.app,box,[q.id for q,r in zip(s.items,s.results) if not r])
        for i, (q, passed) in enumerate(zip(s.items, s.results)):
            rule(box)
            verdict = "未提出" if passed is None else "正解" if passed else "誤答"
            label(box, f"{i+1}　{SUBJECTS[q.subject]}　{verdict}", 17, PURPLE, True)
            label(box, timing(q,int(s.times[i])), 15, SUB)
            label(box, q.prompt, 16, pady=5)
            if not passed:
                button(frame(box, pady=6), f"問{i+1}を白紙から解く",
                       lambda item=q: self.app.single(item, "院試模試から練習"))
            if passed is None:
                continue
            label(box, f"あなたの解答　{s.answers[i]}　　正答　{q.answers[0]}", 16, bold=True)
            note = worked(q.id).feedback(s.answers[i])
            if note:
                label(box, note, 15, PURPLE)
            label(box, q.why, 16, pady=4)


def trends(rows):
    """Compare only like formats and keep the order of same-day submissions."""
    previous = {}
    result = []
    for r in rows:
        key = (r["kind"],r["total"])
        if r["kind"]=="retry":
            # Practice on previously seen questions is excluded from comparisons.
            key += (r["id"],)
        if r["kind"]=="custom":
            # Older sessions without settings do not have a safe comparison group.
            key += (r["topics"] or r["id"],r["minutes"])
        diff = r["score"]-previous[key] if key in previous else None
        result.append((r, diff))
        previous[key] = r["score"]
    return result


def progress(app, kind=None):
    from kit.desktop import button, frame, label, rule, SUB, PURPLE
    box = app.screen("学習記録", "院試ミニ模試の記録", "TIMED PRACTICE")
    label(box, "同じ種類と問題数で比較。オリジナルはテーマと制限時間が同じ回と比べます。", 15, SUB)
    row = frame(box, pady=10)
    button(row, "すべて", lambda: progress(app))
    for key, (title, _, _) in FORMATS.items():
        button(row, title, lambda k=key: progress(app, k))
    row = frame(box, pady=6)
    button(row, "オリジナル", lambda: progress(app,"custom"))
    button(row, "失点の再受験", lambda: progress(app,"retry"))
    button(row, "模試一覧へ", lambda: menu(app))
    with connect() as db:
        entries = [r for r in exams(db) if kind is None or kind == r["kind"]]
    if not entries:
        label(box, "まだこの条件の記録はありません。", 17, pady=10)
    for r, diff in reversed(trends(entries)):
        rule(box)
        title = TITLES[r["kind"]]
        change = "初回" if diff is None else f"前回比 {diff:+d}問"
        if r["kind"]=="retry":
            change = "比較対象外"
        label(box, f"{r['day']}　{title}　{r['score']}/{r['total']} 問正解", 18, bold=True)
        minutes, seconds = divmod(r["seconds"], 60)
        label(box, f"{change}　未提出 {r['total']-r['submitted']}問　{minutes}分{seconds:02}秒", 16, PURPLE)
        if r["kind"]=="custom" and r["topics"]:
            names = "、".join(TOPICS[k].title for k in r["topics"].split())
            label(box, f"制限 {r['minutes']}分　{names}",15,SUB)
        button(frame(box,pady=5),"設問別の結果",lambda row=r: detail(app,row,kind))


def detail(app,row,kind=None):
    from kit.desktop import button, frame, label, rule, SUB, PURPLE
    box = app.screen("学習記録","設問別の結果","EXAM REVIEW")
    title = TITLES[row["kind"]]
    label(box,f"{row['day']}　{title}　{row['score']}/{row['total']} 問正解",17,bold=True)
    button(frame(box,pady=10),"成績に戻る",lambda:progress(app,kind))
    with connect() as db:
        items = questions(db,row["id"])
    if not items:
        label(box,"この回には設問別の記録がありません。",16,SUB)
    repeat_button(app,box,[v["qid"] for v in items if not v["correct"]])
    for item in items:
        q = question(item["qid"])
        rule(box)
        verdict = {1:"正解",0:"誤答",None:"未提出"}[item["correct"]]
        label(box,f"問{item['idx']}　{TOPICS[parse(q.id)[0]].title}　{verdict}",17,PURPLE,True)
        label(box,timing(q,item["seconds"]),15,SUB)
        label(box,q.prompt,16,pady=6)
        button(frame(box,pady=4),"この設問を解き直す",lambda v=q:app.single(v,"模試の記録から"))


def timing(q,seconds):
    if seconds is None:
        return "時間の記録なし"
    over = seconds-q.mins*60
    extra = f"　目安を{over}秒超過" if over>0 else ""
    return f"所要 {seconds//60}分{seconds%60:02}秒　目安 {q.mins}分"+extra


def repeat_button(app,box,keys):
    if not keys:
        return
    from kit.desktop import frame, button
    minutes = sum(question(k).mins for k in keys)
    button(frame(box,pady=6), f"失点だけ再受験　{len(keys)}問・{minutes}分",
           lambda: Exam(app,"retry",repeat=keys))
