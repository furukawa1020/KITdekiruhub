"""Native KIT application. No terminal, accounts or network calls required."""
from datetime import date
import sqlite3
import sys
import tkinter as tk
from tkinter import messagebox

from kit.alerts import Alerts
from kit.editor import Editor
from kit.exam import panel as exercises
from kit.exam.session import Practice
from kit.training.session import Guided
from kit.training.preferences import Plan, settings, save_plan
from kit.training import hub, focus, pause, coach
from kit.training.listening import transcript, differences
from kit.commands.codebook import CASES
from kit.agent import Request, Session, interpret, overview
from kit.commands.budget import minutes, set_time
from kit.commands.mastery import stats
from kit.commands.profiles import TRACKS, apply
from kit.commands.subjects import SUBJECTS
from kit.commands.targets import active, paused, targets, save
from kit.db import connect
from kit.history import history

INK, SUB, PAPER = "#171722", "#636177", "#F8F8F4"
GREEN, PURPLE, PALE = "#C1FA74", "#6845CF", "#E8E3F9"
FONT = {"win32": "Yu Gothic UI", "darwin": "Hiragino Sans"}.get(sys.platform, "Noto Sans CJK JP")


def face(size, bold=False):
    return (FONT, -size, "bold" if bold else "normal")


def frame(parent, **pack):
    box = tk.Frame(parent, bg=parent["bg"])
    box.pack(fill="x", **pack)
    return box


def label(parent, value, size=16, color=INK, bold=False, **pack):
    widget = tk.Label(parent, text=value, anchor="w", justify="left", bg=parent["bg"],
                      fg=color, font=face(size, bold), bd=0, padx=0, pady=0)
    widget.pack(fill="x", **pack)
    widget.bind("<Configure>", lambda e: widget.configure(wraplength=max(120, e.width-4))
                if int(float(widget["wraplength"])) != max(120, e.width-4) else None)
    return widget


def button(box, value, action, bg=PALE, fg=INK, **pack):
    btn = tk.Button(box, text=value, command=action, bg=bg, fg=fg, activebackground=GREEN,
                    activeforeground=INK, relief="flat", bd=0, highlightthickness=0,
                    padx=16, pady=10, font=face(15, True), cursor="hand2")
    btn.pack(side="left", padx=(0, 9), **pack)
    btn.bind("<Enter>", lambda e: btn.config(bg=PURPLE, fg="white"))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg, fg=fg))
    return btn


def entry(box, value="", width=18, **pack):
    field = tk.Entry(box, font=face(17), bg="white", fg=INK, relief="flat", width=width,
                     highlightthickness=1, highlightbackground="#C9C6D4", highlightcolor=PURPLE)
    field.insert(0, value)
    field.pack(side="left", ipady=8, **pack)
    return field


def rule(parent):
    tk.Frame(parent, height=1, bg="#D9D8DF").pack(fill="x", pady=18)


def mascot(parent):
    c = tk.Canvas(parent, width=134, height=84, bg=INK, highlightthickness=0)
    c.pack(pady=(18, 4))
    for i, row in enumerate([
        "      pp      ", "      pp      ", "   gggggggg   ", "  gggggggggg  ",
        " gg  gg  gggg ", " gg  gg  gggg ", " gggggggggggg ", "   gg    gg   ",
    ]):
        for j, block in enumerate(row):
            if block != " ":
                c.create_rectangle(j*9, i*9, j*9+9, i*9+9, outline="",
                                   fill=GREEN if block == "g" else "#AA8FFF")


class Desktop:
    def __init__(self, root):
        self.root = root
        root.title("KIT   /   院試コーチ")
        root.configure(bg=PAPER)
        root.geometry(f"{min(1060, root.winfo_screenwidth()-30)}x{min(760, root.winfo_screenheight()-85)}")
        root.minsize(790, 590)
        root.report_callback_exception = self.error
        self.page = ""
        self.session = None
        self.drafts = {}
        self.nav = {}
        rail = self.rail = tk.Frame(root, bg=INK, width=196)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        mascot(rail)
        label(rail, "KIT", 35, "white", True, padx=33)
        label(rail, "院試コーチ", 14, GREEN, True, padx=34, pady=(0, 14))
        self.tab("今日の提案", self.home)
        self.tab("実装と英語", lambda: hub.show(self))
        self.tab("科目を選ぶ", self.subjects)
        self.tab("復習する", lambda: self.begin(Request(review=True)))
        self.tab("学習記録", self.progress)
        self.tab("志望先と時間", self.settings)
        self.status = label(rail, "●  ローカル保存", 13, GREEN, padx=27, side="bottom", pady=25)
        self.canvas = tk.Canvas(root, bg=PAPER, highlightthickness=0)
        self.scroll = tk.Scrollbar(root, command=self.canvas.yview)
        self.scroll.pack(side="right", fill="y")
        self.canvas.pack(side="right", fill="both", expand=True)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.wrap = tk.Frame(self.canvas, bg=PAPER)
        self.window = self.canvas.create_window((0, 0), anchor="nw", window=self.wrap)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.wrap.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=(0, 0, e.width, max(e.height, self.canvas.winfo_height()))))
        root.bind("<MouseWheel>", lambda e: self.move(-1 if e.delta > 0 else 1))
        root.bind("<Button-4>", lambda e: self.move(-1))
        root.bind("<Button-5>", lambda e: self.move(1))
        self.home()
        self.alerts = Alerts(self)

    def move(self, n):
        if self.wrap.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(n, "units")

    def error(self, kind, exc, trace):
        messagebox.showerror("KIT ｜ 操作を確認してください", str(exc), parent=self.root)

    def tab(self, title, action):
        btn = tk.Button(self.rail, text=title, font=face(16, True), relief="flat", anchor="w",
                        padx=25, pady=8, bg=INK, fg="white", bd=0, highlightthickness=0,
                        activebackground=GREEN, activeforeground=INK, cursor="hand2", command=action)
        btn.pack(fill="x", padx=10, pady=2)
        self.nav[title] = btn

    def screen(self, page, title, kicker):
        self.busy = False
        self.page = page
        self.root.unbind("<Return>")
        for w in self.wrap.winfo_children():
            w.destroy()
        for text, btn in self.nav.items():
            btn.config(bg=GREEN if text == page else INK, fg=INK if text == page else "white")
        self.canvas.yview_moveto(0)
        self.body = box = frame(self.wrap, padx=38, pady=(30, 40))
        label(box, kicker, 14, PURPLE, True)
        label(box, title, 33, INK, True, pady=(6, 8))
        return box

    def home(self):
        from kit.bank import bank
        from kit.training.priority import review_queue
        day = date.today()
        with connect() as db:
            info = overview(db, day)
            count = len(review_queue(db, history(db), day, bank()))
            schools = active(db)
            saved = pause.checkpoint(db, day)
            from kit.exam import papers
            paper_count = len(papers.due(papers.records(db), day))
            from kit.exam import notebook
            review_count = sum(item.status != "定着" and item.due <= day
                               for item in notebook.collect(db, day))
            drill = settings(db)
            suggestions = Session(db, Request()).choices(db)
        title = "今日はここから。" if not info["count"] else f"今日は {info['count']} 問、取り組みました。"
        box = self.screen("今日の提案", title, f"{day:%Y  /  %m  /  %d}     TODAY")
        label(box, f"残りの目安 {info['left']} 分      定期復習 {info['reviews']} 問      自力正解 {info['passed']} 問",
              15, SUB)
        from kit.exam import dashboard
        dashboard.shortcut(self, box, day)
        row = frame(box, pady=(18, 0))
        button(row, "院試の数値演習", lambda: exercises.show(self), INK, GREEN)
        button(row, "今日のコーチ", lambda: coach.show(self), PURPLE, "white")
        button(row, "読解3問", self.read_three)
        from kit.exam import interview
        button(row, "模擬面接", lambda: interview.show(self))
        row = frame(box, pady=(8, 0))
        button(row, f"実装と英語  {drill.minutes}分", self.train, INK, GREEN)
        button(row, "初回チェック", lambda: self.train("diagnosis", 12))
        button(row, "実装模試", self.code_exam)
        from kit.training.mini import MiniExam
        button(row, "英語模試", lambda: MiniExam(self))
        row = frame(box, pady=(8, 0))
        button(row, f"今日の重点復習　{count}問", lambda: focus.show(self),
               PURPLE if count else PALE, "white" if count else INK)
        from kit.training import blind
        button(row, "初見の実装", lambda: blind.start(self, "code"))
        button(row, "初見の英語", lambda: blind.start(self, "english"))
        from kit.exam.after_exam import offer
        offer(self,box)
        if review_count:
            button(frame(box, pady=(8, 0)), f"数値問題の復習　{review_count}問",
                   lambda: notebook.show(self, due_only=True))
        if paper_count:
            button(frame(box, pady=(8, 0)), f"過去問の復習　{paper_count}件", lambda: papers.review(self))
        if saved:
            row = frame(box, pady=(8, 0))
            button(row, f"続きから　残り{saved['minutes']}分", lambda: pause.continue_drill(self), PURPLE, "white")
        rule(box)
        if suggestions:
            q, why = suggestions[0]
            label(box, f"{SUBJECTS[q.subject]}   /   約 {q.mins} 分   /   {why}", 15, PURPLE, True)
            label(box, q.prompt.splitlines()[0], 23, bold=True, pady=(10, 18))
        else:
            label(box, "今日の予定はここまで。追加で解くなら科目を選べます。", 17, pady=(0, 16))
        row = frame(box)
        if suggestions:
            button(row, "ここから始める  →", lambda: self.begin(Request()), INK, GREEN)
        button(row, "5分だけ", lambda: self.begin(Request(limit=5)))
        button(row, "リスクの面接", lambda: self.begin(interpret("リスクの面接")))
        rule(box)
        label(box, "今の気分や、やりたいことは？", 18, bold=True)
        label(box, "例　院試の確率を10分　／　英語を10分　／　固有値　／　今日は疲れた", 14, SUB, pady=(4, 10))
        row = frame(box)
        self.message = entry(row, expand=True, fill="x", padx=(0, 8))
        button(row, "これで始める", self.request, PURPLE, "white")
        self.message.bind("<Return>", lambda e: self.request())
        if not schools:
            row = frame(box, pady=(20, 0))
            button(row, "志望先を設定", self.settings)
            button(row, "通知を設定", lambda: self.alerts.settings())
        else:
            label(box, "  ·  ".join(name for name, _ in schools), 14, SUB, pady=(18, 0))
        if info["deadlines"]:
            from kit.exam import applications
            button(frame(box,pady=6), f"直近の手続き　{len(info['deadlines'])}件",
                   lambda: applications.show(self,soon=True))
        for day, name in info["deadlines"][:3]:
            label(box, f"{day}   {name}", 15, PURPLE, True, pady=3)
        if info["weak"]:
            key = info["weak"]
            label(box, f"直近の記録から、{SUBJECTS[key]}の解き直しがおすすめです。", 15, PURPLE, True, pady=8)

    def read_three(self):
        from kit.training.reader import start_set
        start_set(self)

    def request(self):
        from kit.exam.plan import match_topic
        message = self.message.get()
        if "総合" in message:
            from kit.exam import cross, tutor
            with connect() as db:
                plan = cross.interpret(message, cross.defaults(db))
            return tutor.show(self, plan)
        from kit.exam import dashboard
        from kit.exam.pilot import interpret_goal
        goal = interpret_goal(message)
        if goal:
            return dashboard.show(self, goal)
        key = match_topic(message)
        if key:
            return exercises.direct(self, key)
        self.begin(interpret(message))

    def subjects(self):
        box = self.screen("科目を選ぶ", "何から始める？", "PRACTICE")
        label(box, "科目を選ぶと、その分野の次の問題から始まります。", 15, SUB)
        for i, (key, name) in enumerate(SUBJECTS.items()):
            if i % 2 == 0:
                row = frame(box, pady=(15, 0))
            btn = button(row, name, lambda s=key: self.begin(Request(focus=s)),
                         INK if i % 2 == 0 else PALE, GREEN if i % 2 == 0 else INK,
                         expand=True, fill="x")
            btn.configure(width=16, pady=14)

    def code_exam(self):
        from kit.training.codeexam import CodeExam
        with connect() as db:
            self.session = CodeExam(db)
        self.next_question()

    def train(self, kind="daily", limit=None):
        with connect() as db:
            self.session = Guided(db, kind, limit)
        self.next_question()

    def begin(self, req):
        with connect() as db:
            self.session = Session(db, req)
        self.next_question()

    def end_session(self):
        from kit.exam import dashboard
        if isinstance(self.session, dashboard.Route):
            return dashboard.summary(self)
        from kit.training.wrap import show
        if isinstance(self.session, Practice):
            return exercises.recap(self)
        if self.session.total:
            show(self)
        else:
            self.home()

    def next_question(self):
        s = self.session
        with connect() as db:
            q = s.advance(db)
            if q:
                from kit.training.exposure import opened
                opened(db, q, s.day)
        if not q:
            if s.total:
                return self.end_session()
            box = self.screen("", "今の条件で解ける問題はありません", "SESSION")
            if s.request.review:
                label(box, "復習期日と時間枠を確認しました。次は別の科目も選べます。")
            else:
                label(box, "時間を長くするか、別の科目を選んでください。")
            button(frame(box, pady=20), "今日の提案へ", self.home, INK, GREEN)
            return
        box = self.screen("復習する" if s.request.review else "", SUBJECTS[q.subject],
                          f"{'TEST' if s.exam else q.id.upper()}     /     約 {q.mins} 分     /     {s.reason}")
        self.busy = True
        self.timebox = s.limit if s.exam else q.mins
        if s.exam:
            extra = "入力例の実行は可能です。" if q.subject == "code" else "ヒントなしで答えましょう。"
            label(box, f"本提出は1回。制限 {s.limit} 分。" + extra, 16, PURPLE, True)
        if q.subject == "oral" or (q.subject == "english" and q.answers[0] == "@self"):
            from kit.training.clock import track
            self.speech_clock = label(box, "", 16, PURPLE, True)
            track(self.speech_clock, s.started, q.mins)
        elif q.subject in ("code", "english") or q.id.startswith("v-x-"):
            from kit.training.clock import track
            track(label(box, "", 16, PURPLE, True), s.started, self.timebox)
        label(box, q.prompt, 22, bold=True, pady=(14, 18))
        if q.id.startswith("v-x-"):
            label(box, "整数・小数・分数で正確に入力します。例　−3　0.5　2/7", 15, SUB, pady=(0, 10))
        if q.id in CASES or q.id.startswith("v-x-") or (q.subject == "english" and q.answers[0] != "@self"):
            confidence = frame(box, pady=(0, 9))
            self.certainty = tk.StringVar(self.root)
            for value in ("自信あり", "迷った", "勘"):
                tk.Radiobutton(confidence, text=value, value=value, variable=self.certainty,
                               command=self.rate, tristatevalue="未選択", font=face(14), bg=PAPER, fg=SUB,
                               activebackground=PAPER).pack(side="left", padx=(0, 14))
        self.hint_area = frame(box)
        if transcript(q):
            self.player = hub.Player(self, q, box)
        self.actions = frame(box)
        if q.id in CASES:
            self.editor = Editor(self, q)
        elif q.answers[0] == "@self":
            label(self.actions, "手元で書くか、声に出してから解答例を確認しましょう。", 15, SUB)
            button(frame(self.actions, pady=12), "解答例と評価の観点", self.rubric, INK, GREEN)
        else:
            row = frame(self.actions, pady=(0, 12))
            self.answer = entry(row, fill="x", expand=True, padx=(0, 8))
            self.answer.focus_set()
            button(row, "採点する", self.submit, INK, GREEN)
            self.answer.bind("<Return>", lambda e: self.submit())
        row = frame(box, pady=(8, 0))
        if not s.exam:
            if transcript(q):
                self.hint_button = self.player.script_button
            else:
                self.hint_button = button(row, "ヒント", self.hint)
            self.stage = 0
            if isinstance(s, Practice):
                if s.helped:
                    label(box, "この問題は中断前にヒントを開いています。", 15, SUB)
                button(row, "中断して保存", lambda: exercises.show(self))
            else:
                from kit.exam import dashboard
                from kit.exam.rounds import Run
                if isinstance(s, Run):
                    from kit.exam import tutor
                    if s.helped:
                        label(box, "中断前のヒント利用を引き継ぎました。", 15, SUB)
                    button(row, "中断して保存", lambda: tutor.show(self, s.plan))
                elif isinstance(s, dashboard.Route):
                    if s.helped:
                        label(box, "中断前のヒント利用を引き継ぎました。", 15, SUB)
                    button(row, "中断して保存", lambda: dashboard.show(self, s.goal))
                else:
                    button(row, "保留して次へ", self.next_question)
        button(row, "終了", self.end_session)

    def rate(self):
        self.session.confidence = self.certainty.get()

    def hint(self):
        from kit.training.hints import ladder
        steps = ladder(self.session.current)
        if self.stage < len(steps):
            from kit.exam.pilot import Route
            from kit.exam.rounds import Run
            if isinstance(self.session, (Practice, Route, Run)):
                with connect() as db:
                    self.session.mark_hint(db)
            self.session.helped = True
            title, tip = steps[self.stage]
            label(self.hint_area, f"{title}　{tip}", 16, PURPLE, True, pady=5)
            self.stage += 1
            if self.stage < len(steps):
                self.hint_button.configure(text="次のヒント")
            else:
                self.hint_button.configure(state="disabled")

    def rubric(self):
        q = self.session.current
        if q.subject in ("oral", "english"):
            from time import monotonic
            self.session.spoken = monotonic()
            self.speech_clock.destroy()
            seconds = self.session.spoken - self.session.started
            label(self.hint_area, f"解答例を開くまで {seconds:.0f}秒　目安 {q.mins}分", 15, PURPLE)
        for w in self.actions.winfo_children():
            w.destroy()
        label(self.actions, q.answers[1], 17, PURPLE, True)
        label(self.actions, q.why, 16, pady=10)
        row = frame(self.actions)
        button(row, "説明できた", lambda: self.submit(True), INK, GREEN)
        button(row, "もう一度復習", lambda: self.submit(False))

    def submit(self, rating=None):
        s = self.session
        q = s.current
        mode = "desktop" if rating is None else "desktop/自己評価"
        if s.exam:
            from time import monotonic
            s.submitted = monotonic()
            mode = "blind/english"
        answer = self.answer.get() if rating is None else None
        self.dict_notes = []
        if transcript(q):
            if self.player.running:
                raise ValueError("音声が終わってから採点してください。")
            if not self.player.plays:
                s.helped = True
            if q.id.startswith("dict"):
                self.dict_notes = differences(answer, q.answers[0])
        with connect() as db:
            ok, when = s.finish(db, answer, rating=rating, mode=mode)
        self.feedback(q, ok, when, answer)

    def feedback(self, q, ok, when, answer=None):
        s = self.session
        title = ("支援ありで正解" if s.helped else "正解です。") if ok else "ここを押さえよう。"
        if ok and s.confidence == "勘" and not s.helped:
            title = "正解です。根拠も確かめよう。"
        if s.exam:
            if q.subject == "code":
                title = "時間内に全ケース通過" if ok else "未通過"
            if s.elapsed > 60*s.limit:
                title = "時間切れ"
            elif ok and s.confidence == "勘":
                title = "正解。初回の通過は保留"
        if q.answers[0] == "@self" and q.id not in CASES:
            title = "自己評価　説明できた" if ok else "自己評価　もう一度復習"
        box = self.screen("", title, f"{SUBJECTS[q.subject]}    /    {q.id.upper()}")
        if q.subject == "code" and not s.exam:
            self.drafts.pop(q.id, None)
        if getattr(s, "exam_error", None):
            label(box, s.exam_error, 15, SUB)
        solution = q.answers[1] if q.answers[0] == "@self" else q.answers[0]
        label(box, f"解答例　{solution}", 20, PURPLE, True, pady=10)
        if transcript(q):
            if q.id.startswith("dict"):
                for note in self.dict_notes:
                    label(box, note, 17, PURPLE)
            else:
                label(box, transcript(q), 18)
        label(box, q.why, 18, pady=6)
        if q.id.startswith("v-x-"):
            exercises.feedback(self, box, q, answer)
        if q.subject in ("code", "english"):
            elapsed = s.elapsed
            outcome = "目安以内" if elapsed <= self.timebox * 60 else "目安を超過"
            label(box, f"{elapsed:.0f}秒 / {self.timebox}分　{outcome}", 15, SUB)
        from kit.training.confidence import advice
        tip = advice(s.confidence, ok)
        if tip:
            label(box, tip, 16, PURPLE, True, pady=10)
        rule(box)
        from kit.exam import dashboard
        from kit.exam.rounds import Run
        if isinstance(s, Run):
            label(box, f"次の復習は {when.month}月{when.day}日。")
        else:
            label(box, f"次の復習は {when.month}月{when.day}日。今回の自力正解は {s.passed}/{s.total} 問です。")
        if isinstance(s, Run):
            from kit.exam import tutor
            return tutor.follow(self, box, s.remaining_plan())
        if isinstance(s, dashboard.Route):
            return dashboard.follow(self, box, s, ok)
        row = frame(box, pady=20)
        if isinstance(s, Practice):
            if s.total < len(s.items):
                button(row, "次の問題へ", self.next_question, INK, GREEN)
                button(row, "中断して保存", lambda: exercises.show(self))
            button(row, "セットの結果", self.end_session)
            return
        if not s.request.one and s.remaining > 0:
            button(row, "次へ  →", self.next_question, INK, GREEN)
            button(row, "今日はここまで", self.end_session)
            if isinstance(s, Guided) and s.kind == "daily":
                button(row, "中断して保存", lambda: pause.save_and_leave(self))
        else:
            button(row, "今回のまとめへ", self.end_session, INK, GREEN)

        if q.subject in ("code", "english"):
            button(frame(box), "今日のコーチ", lambda: coach.show(self))

        from kit.training.select import objective
        if objective(q) and (not ok or s.helped or s.confidence == "勘"):
            from kit.training.mistakes import controls
            controls(box, s, q)
            from kit.training.select import sibling
            with connect() as db:
                other = sibling(q, history(db), 30, s.tried)
            row = frame(box, pady=(10, 0))
            button(row, "白紙で解き直す", lambda: self.single(q))
            if other:
                button(row, "同じ技能の初見問題", lambda: self.single(other), PURPLE, "white")
        elif objective(q) and s.request.one and not s.exam:
            from kit.bank import bank
            from kit.training.priority import transfers
            from kit.training.skills import skill
            items = bank()
            with connect() as db:
                candidates = transfers(history(db), s.day, items)
            for key, why in candidates.items():
                other = items[key]
                if other.subject == q.subject and skill(key, other.subject) == skill(q.id, q.subject):
                    label(box, "日をあけて自力で正解。別の問題でも試してみよう。", 16, PURPLE)
                    button(frame(box, pady=8), f"初見類題へ　約{other.mins}分",
                           lambda item=other, reason=why: self.single(item, reason), INK, GREEN)
                    break

    def single(self, q, reason=None):
        from kit.training.session import Single
        with connect() as db:
            self.session = Single(db, q, reason)
        self.drafts.pop(q.id, None)
        self.next_question()

    def progress(self):
        box = self.screen("学習記録", "どこまで解けた？", "PROGRESS")
        with connect() as db:
            rows = history(db)
            info = overview(db, date.today())
        tip = "まずは1問から。" if not rows else f"これまでの演習は {len(rows)} 回です。"
        if info["weak"]:
            tip += f" 直近7日の復習候補は{SUBJECTS[info['weak']]}です。"
        label(box, tip, 16, SUB)
        from kit.training.panel import evidence
        from kit.training import results
        row = frame(box, pady=(12, 0))
        button(row, "初見と解き直しを見る", lambda: evidence(self, rows), INK, GREEN)
        button(row, "模試の記録", lambda: results.show(self))
        from kit.training.external import Results
        button(row, "英語試験の実測値", lambda: Results(self))
        from kit.training import week
        row = frame(box, pady=(8, 0))
        button(row, "この7日間", lambda: week.show(self))
        from kit.training import mistakes
        button(row, "誤答ノート", lambda: mistakes.show(self))
        from kit.commands.backup import export
        button(row, "記録のバックアップ", lambda: export(self))
        from kit.training import proof
        row = frame(box, pady=(8, 0))
        from kit.training import reader
        button(row, "読解の答えと根拠", lambda: reader.report(self))
        button(row, "初回の通過と失点", lambda: proof.show(self))
        button(row, "院試の記録", lambda: exercises.progress(self))
        from kit.exam import papers
        from kit.exam import interview
        row = frame(box, pady=(8, 0))
        button(row, "過去問の記録", lambda: papers.show(self))
        button(row, "面接の記録", lambda: interview.log(self))
        from kit.exam import timed
        button(row, "院試模試の記録", lambda: timed.progress(self))
        from kit.exam import notebook
        button(frame(box, pady=(8, 0)), "数値問題の復習ノート", lambda: notebook.show(self))
        rule(box)
        label(box, "各問題の直近の自力正解数  /  解いた問題数", 14, PURPLE, True)
        for key, (wins, seen) in stats(rows).items():
            row = frame(box, pady=5)
            tk.Label(row, text=SUBJECTS[key], anchor="w", font=face(15), bg=PAPER,
                     fg=INK, width=20).pack(side="left")
            tk.Label(row, text=f"{wins} / {seen}" if seen else "未着手", font=face(14),
                     bg=PAPER, fg=SUB, width=10).pack(side="right")
            bar = tk.Frame(row, height=9, bg=PALE)
            bar.pack(side="left", expand=True, fill="x")
            if wins:
                tk.Frame(bar, bg=PURPLE).place(relwidth=wins/seen, relheight=1)

    def settings(self):
        box = self.screen("志望先と時間", "併願と学習時間", "SETTINGS")
        label(box, "チェックを外すと選題の対象から外れます。試験日未定なら空欄で登録できます。", 15, SUB)
        with connect() as db:
            drill = settings(db)
            saved = dict(targets(db))
            inactive = paused(db)
            minutes(db, date.today())
            base = dict(db.execute("SELECT * FROM budget")).get("*", 30)
        from kit.exam import applications
        button(frame(box, pady=8), "出願の手続き", lambda: applications.show(self))
        self.tracks = {}
        for key, (name, info, _, _) in TRACKS.items():
            row = frame(box, pady=(18, 0))
            chosen = tk.BooleanVar(self.root, value=(not saved or name in saved) and name not in inactive)
            tk.Checkbutton(row, text=name, variable=chosen, width=31, anchor="w", bg=PAPER, activebackground=PAPER,
                           fg=INK, font=face(16, True)).pack(side="left")
            date_field = entry(row, saved.get(name) or "", width=12)
            self.tracks[key] = chosen, date_field
            label(box, info, 14, SUB)
        label(box, "2027年度の参考情報です。日付は YYYY-MM-DD 形式です。", 13, SUB, pady=12)
        rule(box)
        row = frame(box)
        self.duration = entry(row, str(base), width=6)
        label(row, "  分 / 日　曜日別の設定がある日はそちらを優先します。", 14, SUB, padx=6)
        label(box, "実装と英語の集中練習", 17, bold=True, pady=(18, 5))
        row = frame(box)
        self.drill_time = entry(row, str(drill.minutes), width=5)
        label(row, "分 / 回　　 実装", 15, padx=8, side="left")
        self.share = entry(row, str(drill.percent), width=5)
        label(row, "％　残りを英語に配分", 15, padx=8)
        label(box, "5〜90分。復習と残り時間を優先します。0％で英語のみ、100％で実装のみ。", 14, SUB, pady=6)
        row = frame(box, pady=18)
        button(row, "保存して今日の提案へ", self.save_settings, INK, GREEN)
        button(row, "教材と環境を確認", self.inspect)

    def inspect(self):
        from kit.commands.doctor import checks
        lines = checks()
        messagebox.showinfo("KIT ｜ 教材と保存先", "\n".join(lines) +
                            "\n\n音声の再生は「実装と英語」→「聞き取り」で試せます。",
                            parent=self.root)

    def save_settings(self):
        values = [(k, date.fromisoformat(f.get().strip()).isoformat() if f.get().strip() else None)
                  for k, (checked, f) in self.tracks.items() if checked.get()]
        with connect() as db:
            save_plan(db, Plan(int(self.drill_time.get()), int(self.share.get())))
            set_time(db, int(self.duration.get()))
            paused(db)
            for key, (checked, _) in self.tracks.items():
                if not checked.get():
                    db.execute("INSERT OR IGNORE INTO paused VALUES(?)", (TRACKS[key][0],))
            for k, exam in values:
                apply(db, k, exam)
                save(db, TRACKS[k][0], exam)
        self.home()


def launch():
    root = tk.Tk()
    try:
        Desktop(root)
    except (ValueError, OSError, sqlite3.Error) as exc:
        messagebox.showerror("KIT", str(exc), parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    launch()
