from datetime import datetime
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox

from kit.agent import Request, overview
from kit.db import connect
from kit.reminders import exam_only, integrated
from kit.reminders import alarm_calendar, claim, configure, preferences, snooze, targeted, suggestion


class Alerts:
    def __init__(self, app):
        self.app = app
        self.root = app.root
        self.popup = None
        self.app.tab("通知", self.settings)
        self.refresh()
        self.timer = self.root.after(1500, self.tick)
        self.root.bind("<Destroy>", self.stop, add="+")

    def stop(self, event):
        if event.widget is self.root:
            self.root.after_cancel(self.timer)

    def refresh(self):
        with connect() as db:
            pref = preferences(db)
        state = f"通知  {pref['at']}" if pref["enabled"] else "通知オフ"
        self.app.status.config(text=f"●  {state}\nローカル保存")
        self.enabled = pref["enabled"]

    def tick(self):
        try:
            if self.popup is None and not self.app.busy:
                with connect() as db:
                    notify = claim(db, datetime.now())
                if notify:
                    self.show()
        except (sqlite3.Error, OSError, ValueError):
            self.app.status.config(text="通知設定を確認")
        finally:
            self.timer = self.root.after(30000, self.tick)

    def settings(self):
        from kit.desktop import label, frame, entry, button, rule, INK, SUB, GREEN
        box = self.app.screen("通知", "学習の通知を設定する", "REMINDER")
        with connect() as db:
            pref = preferences(db)
            self.focused = tk.BooleanVar(self.root, value=targeted(db))
            self.exam_focus = tk.BooleanVar(self.root, value=exam_only(db))
            self.integrated = tk.BooleanVar(self.root, value=integrated(db))
        state = "オン" if pref["enabled"] else "オフ"
        label(box, f"アプリの通知は現在 {state} です。時刻は端末の現地時間です。", 16, SUB)
        from kit.desktop import face, PAPER
        tk.Checkbutton(box, text="実装・英語のうち、今日まだ解いていない科目を知らせる",
                       variable=self.focused, bg=PAPER, fg=INK, activebackground=PAPER,
                       font=face(16, True)).pack(anchor="w", pady=(15, 0))
        label(box, "配分が0％の科目は対象外。下の「この時刻に通知」で保存します。", 14, SUB)
        tk.Checkbutton(box, text="院試Agentの10分枠に候補がある日だけ通知（上の指定より優先）",
                       variable=self.exam_focus, bg=PAPER, fg=INK, activebackground=PAPER,
                       font=face(15, True)).pack(anchor="w", pady=(10, 0))
        tk.Checkbutton(box, text="総合おまかせに候補がある日だけ通知（最優先）",
                       variable=self.integrated, bg=PAPER, fg=INK, activebackground=PAPER,
                       font=face(15, True)).pack(anchor="w", pady=(10, 0))
        row = frame(box, pady=18)
        self.clock = entry(row, pref["at"], width=7, padx=(0, 10))
        button(row, "この時刻に通知", lambda: self.save(True), INK, GREEN)
        button(row, "オフにする", lambda: self.save(False))
        label(box, "アプリの起動中に、学習のある日のみ1回お知らせします。"
              "最小化していても届きます。終了中と休養日は通知しません。すべて未選択の場合、1問でも解くとその日の通知を止めます。", 16)
        button(frame(box, pady=16), "テスト通知を表示", lambda: self.show(test=True))
        rule(box)
        label(box, "アプリを閉じている時間にも知らせる", 19, bold=True)
        label(box, "下のボタンで予定ファイルを保存し、PCやスマホのカレンダーに読み込んでください。"
              "端末の予定通知を許可する必要があります。学習済みの日も届き、アプリ内の通知とは別に管理されます。",
              15, SUB, pady=10)
        button(frame(box), "繰り返し予定を保存", self.export)

    def save(self, enabled):
        with connect() as db:
            value = self.clock.get() if enabled else preferences(db)["at"]
            configure(db, enabled, value)
            targeted(db, self.focused.get())
            exam_only(db, self.exam_focus.get())
            integrated(db, self.integrated.get())
        if not enabled:
            self.close_popup()
        self.refresh()
        self.settings()

    def export(self):
        with connect() as db:
            content = alarm_calendar(db, self.clock.get(), datetime.now())
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".ics",
                                            initialfile="KIT-study.ics",
                                            filetypes=[("iCalendar", "*.ics")])
        if path:
            with Path(path).open("xb") as f:
                f.write(content.encode("utf-8"))
            messagebox.showinfo("KIT", "保存しました。カレンダーに読み込んでください。", parent=self.root)

    def close_popup(self):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None

    def show(self, test=False):
        from kit.desktop import label, frame, button, GREEN, INK, PAPER, PURPLE
        if self.popup is not None:
            self.popup.lift()
            return
        with connect() as db:
            day = datetime.now().date()
            info = overview(db, day)
            self.cross_mode = integrated(db)
            self.exam_mode = not self.cross_mode and exam_only(db)
            if self.cross_mode:
                from kit.exam.cross import candidates, defaults
                items = candidates(db, day, defaults(db))
            self.pick = suggestion(db, day) if not self.cross_mode and not self.exam_mode and targeted(db) else None
            if self.exam_mode:
                from kit.exam.pilot import plan
                items = plan(db, day)
        window = self.popup = tk.Toplevel(self.root, bg=PAPER, highlightbackground=PURPLE, highlightthickness=2)
        window.title("KIT ｜ 今日の1問")
        window.attributes("-topmost", True)
        window.protocol("WM_DELETE_WINDOW", self.close_popup)
        body = frame(window, padx=22, pady=18)
        label(body, "KIT    /    テスト通知" if test else "KIT    /    今日の1問", 14, PURPLE, True)
        title = "5分だけ、一緒に解こう。"
        line = f"復習の候補が {info['reviews']} 問あります。" if info["reviews"] else "今の配分から次の1問を選びます。"
        if self.exam_mode:
            title = "院試Agentの提案"
            line = (f"{items[0].topic.title}　約{items[0].topic.minutes}分　{items[0].reason}"
                    if items else "今は提案できる問題がありません。")
        if self.cross_mode:
            from kit.commands.subjects import SUBJECTS
            title = "総合おまかせ"
            line = (f"{SUBJECTS[items[0].q.subject]}　約{items[0].q.mins}分　{items[0].why}"
                    if items else "今は提案できる問題がありません。")
        if self.pick:
            from kit.commands.subjects import SUBJECTS
            q, reason = self.pick
            title = f"{SUBJECTS[q.subject]}を1問、約{q.mins}分。"
            line = reason
        label(body, title, 24, bold=True, pady=(6, 8))
        if info["deadlines"]:
            line += "  近い締切もあります。"
        label(body, line, 15)
        row = frame(body, pady=(17, 0))
        button(row, "始める", self.start, INK, GREEN)
        button(row, "10分後", lambda: self.later(test))
        button(row, "今日は休む", self.close_popup)
        button(row, "今日のコーチ", self.coach)
        button(frame(body, pady=4), "院試Agentで計画を見る", self.exam_plan)
        if info["deadlines"]:
            button(frame(body, pady=4), f"直近の手続き　{len(info['deadlines'])}件", self.deadlines)
        window.update_idletasks()
        w, h = max(470, window.winfo_reqwidth()), window.winfo_reqheight()
        window.geometry(f"{w}x{h}+{max(0, window.winfo_screenwidth()-w-32)}+"
                        f"{max(0, window.winfo_screenheight()-h-100)}")
        window.bell()

    def later(self, test=False):
        if not test:
            with connect() as db:
                snooze(db, datetime.now())
        self.close_popup()

    def deadlines(self):
        from kit.exam import applications
        self.close_popup()
        self.root.deiconify()
        self.root.lift()
        if not self.app.busy:
            applications.show(self.app, soon=True)

    def exam_plan(self):
        from kit.exam import dashboard
        self.close_popup()
        self.root.deiconify()
        self.root.lift()
        if not self.app.busy:
            dashboard.show(self.app)

    def coach(self):
        from kit.training import coach
        self.close_popup()
        self.root.deiconify()
        self.root.lift()
        if not self.app.busy:
            coach.show(self.app)

    def start(self):
        if getattr(self, "exam_mode", False):
            return self.exam_plan()
        self.close_popup()
        self.root.deiconify()
        self.root.lift()
        if self.app.busy:
            return
        if getattr(self, "cross_mode", False):
            from kit.exam import tutor
            return tutor.show(self.app)
        if self.pick:
            self.app.single(*self.pick)
        else:
            self.app.begin(Request(limit=5))
