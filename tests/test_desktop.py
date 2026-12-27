import os
import unittest

from kit.db import connect
from kit.history import history
from tests.base import Case


@unittest.skipUnless(os.environ.get("DISPLAY"), "Tk display required")
class DesktopTest(Case):
    def setUp(self):
        super().setUp()
        import tkinter as tk
        from kit.desktop import Desktop
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = Desktop(self.root)
        self.root.update()

    def test_launch_quiz(self):
        app = self.app
        app.settings()
        app.save_settings()
        self.assertEqual(len(self.cli("target").splitlines()), 3)
        app.message.insert(0, "英語を5分")
        app.request()
        app.hint()
        app.answer.insert(0, app.session.current.answers[0])
        app.submit()
        with connect() as db:
            self.assertTrue(history(db)[0]["helped"])
        app.home()
        app.message.insert(0, "リスクの面接")
        app.request()
        app.rubric()
        app.submit(True)
        self.assertIn("自己評価", self.cli("history"))
        app.progress()
        self.root.update()
        self.assertEqual(app.page, "学習記録")

    def test_pause_track(self):
        from kit.commands.targets import active
        from kit.commands.profiles import TRACKS
        app = self.app
        app.settings()
        app.save_settings()
        app.settings()
        app.tracks["risk"][0].set(False)
        app.save_settings()
        with connect() as db:
            self.assertNotIn(TRACKS["risk"][0], dict(active(db)))
        app.settings()
        self.assertFalse(app.tracks["risk"][0].get())

    def test_notification(self):
        alerts = self.app.alerts
        alerts.settings()
        alerts.save(True)
        self.assertTrue(alerts.enabled)
        alerts.show(test=True)
        self.root.update()
        self.assertIsNotNone(alerts.popup)
        alerts.start()
        self.assertIsNone(alerts.popup)
        self.assertTrue(self.app.busy)
        alerts.settings()
        alerts.save(False)
        self.assertFalse(alerts.enabled)

    def test_editor(self):
        from unittest.mock import patch
        from time import monotonic, sleep
        from kit.agent import Request
        from kit.db import home
        self.app.begin(Request(focus="code"))
        editor = self.app.editor
        self.assertEqual(editor.q.id, "code1")
        editor.code.insert("end", "print(sum(i for i in map(int,input().split()) if i%2==0))")
        with patch("kit.editor.messagebox.askokcancel", return_value=False):
            editor.run()
        self.assertFalse(editor.running)
        with patch("kit.editor.messagebox.askokcancel", return_value=True):
            editor.run()
        until = monotonic()+10
        while editor.running and monotonic() < until:
            self.root.update()
            sleep(.02)
        self.assertEqual(len(list((home() / "solutions").glob("code1-*.py"))), 1)
        self.assertEqual(self.app.session.passed, 1)
        self.assertIn("desktop/judge", self.cli("history"))

    def test_daily_popup_and_snooze(self):
        from datetime import datetime
        from kit.reminders import preferences, configure
        alerts = self.app.alerts
        with connect() as db:
            configure(db, True, datetime.now().strftime("%H:%M"))
        self.root.after_cancel(alerts.timer)
        alerts.tick()
        self.root.update()
        self.assertIsNotNone(alerts.popup)
        alerts.later()
        self.assertIsNone(alerts.popup)
        with connect() as db:
            self.assertTrue(preferences(db)["snooze"])

    def test_guided(self):
        self.app.train("diagnosis", 12)
        self.assertEqual(self.app.session.current.subject, "code")
        self.app.next_question()
        self.assertEqual(self.app.session.current.subject, "english")
        self.app.train()
        self.assertEqual(self.app.session.limit, 15)

    def test_evidence(self):
        from kit.training.panel import evidence
        evidence(self.app, [])
        self.root.update()
        self.assertEqual(self.app.page, "学習記録")

    def test_blank(self):
        from kit.bank import lookup
        self.app.drafts["code1"] = "old answer"
        self.app.single(lookup("code1"))
        self.assertNotIn("old answer", self.app.editor.code.get("1.0", "end"))
        self.app.single(lookup("gram1"))
        self.app.answer.insert(0, "have")
        self.app.submit()
        self.assertEqual(self.app.session.passed, 0)

    def test_stepwise(self):
        from kit.bank import lookup
        self.app.single(lookup("hash1"))
        for i in range(1, 4):
            self.app.hint()
            self.assertEqual(self.app.stage, i)
            self.assertTrue(self.app.session.helped)
        self.app.hint()
        self.assertEqual(self.app.stage, 3)

    def test_restore_without_run(self):
        from kit.bank import lookup
        from unittest.mock import patch
        self.app.single(lookup("code2"))
        self.app.editor.code.insert("end", "raise RuntimeError()")
        self.app.editor.save()
        self.app.single(lookup("code2"))
        with patch("kit.editor.messagebox.askokcancel", return_value=True):
            self.app.editor.restore()
        self.assertIn("RuntimeError", self.app.editor.code.get("1.0", "end"))
        self.assertFalse(self.app.editor.running)
        self.assertTrue(self.app.session.helped)

    def test_audio_page(self):
        from kit.training import hub
        self.app.nav["実装と英語"].invoke()
        self.assertEqual(self.app.page, "実装と英語")
        hub.start(self.app, "dict")
        self.app.hint()
        self.app.answer.insert(0, "please check email")
        self.app.submit()
        self.assertIn("抜けた語　your", self.app.dict_notes)
        hub.show(self.app, "code")
        hub.start(self.app, "debug")
        self.assertEqual(self.app.session.current.subject, "trace")

    def test_mini_window(self):
        from kit.training.mini import MiniExam
        exam = MiniExam(self.app)
        for q in exam.paper.items:
            exam.field.insert(0, q.answers[0])
            exam.submit()
        self.root.update()
        self.assertTrue(exam.paper.saved)

    def test_custom_drill(self):
        from kit.training.preferences import Plan, settings
        app = self.app
        for share, target in [(0, "english"), (100, "code")]:
            app.settings()
            for widget, value in [(app.share, share), (app.drill_time, 20)]:
                widget.delete(0, "end")
                widget.insert(0, str(value))
            app.save_settings()
            app.train()
            self.assertEqual(app.session.current.subject, target)
            with connect() as db:
                self.assertEqual(settings(db), Plan(20, share))
                self.assertTrue(all(q.subject == target for q, _ in app.session.choices(db)))
        with self.assertRaises(ValueError):
            Plan(2, 101)

    def test_targeted_popup(self):
        from kit.history import record
        from kit.bank import lookup
        with connect() as db:
            record(db, lookup("code1"), True, mode="desktop/judge")
        alerts = self.app.alerts
        alerts.settings()
        alerts.focused.set(True)
        alerts.save(True)
        alerts.show(test=True)
        self.assertEqual(alerts.pick[0].subject, "english")
        alerts.start()
        self.assertEqual(self.app.session.current, alerts.pick[0])
        self.assertEqual(self.app.session.reason, alerts.pick[1])

    def test_session_end(self):
        from kit.bank import lookup
        self.app.single(lookup("warm2"))
        self.app.answer.insert(0, "wrong")
        self.app.submit()
        self.app.next_question()
        self.root.update()
        lines = [x["text"] for x in self.app.body.winfo_children() if "text" in x.keys()]
        self.assertTrue(any("明日" in line and "WARM2" in line for line in lines))

    def test_exam_preserves_unsaved_practice(self):
        from kit.commands.codebook import CASES
        from kit.training import drafts
        app = self.app
        saved = {k: "practice answer" for k in CASES}
        app.drafts.update(saved)
        app.code_exam()
        key = app.session.current.id
        drafts.write(key, "previous draft")
        self.assertNotIn(saved[key], app.editor.code.get("1.0", "end"))
        app.editor.code.insert("end", "print(1)")
        self.root.update()
        app.editor.save()
        self.assertEqual(app.drafts, saved)
        self.assertEqual(drafts.read(key), "previous draft")

    def test_first_submission_to_next_day(self):
        from datetime import date, datetime, timedelta
        from time import monotonic, sleep
        from unittest.mock import patch
        from kit.reminders import configure, targeted, claim
        from kit.training.metrics import recovery, breakdown
        from kit.training.skills import skill
        app = self.app
        app.train("diagnosis", 12)
        question = app.session.current
        editor = app.editor
        editor.code.insert("end", "print(0)")
        with patch("kit.editor.messagebox.askokcancel", return_value=True):
            editor.run()
        stop = monotonic()+10
        while editor.running and monotonic() < stop:
            self.root.update()
            sleep(.02)
        self.assertIsNotNone(editor.failure_id)
        editor.retry.invoke()
        app.end_session()
        yesterday = date.today() - timedelta(days=1)
        with connect() as db:
            self.assertEqual(len(history(db)), 1)
            db.execute("UPDATE attempts SET day=?", (str(yesterday),))
            configure(db, True, "20:00")
            targeted(db, True)
        with connect() as db:
            self.assertTrue(claim(db, datetime.combine(date.today(), datetime.min.time()).replace(hour=20)))
        app.alerts.show()
        app.alerts.start()
        self.assertEqual(app.session.current.id, question.id)
        self.assertNotIn("print(0)", app.editor.code.get("1.0", "end"))
        app.editor.code.insert("end", "print(sum(x for x in map(int, input().split()) if x%2==0))")
        with patch("kit.editor.messagebox.askokcancel", return_value=True):
            app.editor.run()
        stop = monotonic()+10
        while app.editor.running and monotonic() < stop:
            self.root.update()
            sleep(.02)
        with connect() as db:
            rows = history(db)
            self.assertEqual(recovery(rows)[question.id], (str(yesterday), str(date.today())))
            score = breakdown(rows)[skill(question.id, question.subject)]
            self.assertEqual((score.fresh, score.unaided, score.repeats), (1, 0, 1))

    def test_inspect(self):
        from unittest.mock import patch
        self.app.settings()
        with patch("kit.desktop.messagebox.showinfo") as show:
            self.app.inspect()
        self.assertIn("テストケース", show.call_args.args[1])
        self.assertIn("書き取り", show.call_args.args[1])

    def test_focus_page(self):
        from kit.training import focus
        from kit.bank import lookup
        from kit.history import record
        from datetime import date, timedelta
        focus.show(self.app)
        with connect() as db:
            record(db, lookup("gram1"), False, day=date.today()-timedelta(days=1))
        focus.show(self.app)
        button = next(w for row in self.app.body.winfo_children() for w in row.winfo_children()
                      if "text" in w.keys() and "GRAM1" in w["text"])
        button.invoke()
        self.assertEqual(self.app.session.current.id, "gram1")

    def test_retry_from_exam(self):
        from kit.training.mini import MiniExam
        from kit.training.results import english_history
        exam = MiniExam(self.app)
        exam.field.insert(0, "wrong")
        exam.submit()
        exam.finish()
        retry = next(w for row in self.app.body.winfo_children() for w in row.winfo_children()
                     if "text" in w.keys() and "この問題を解き直す" in w["text"])
        retry.invoke()
        self.assertEqual(self.app.session.current, exam.paper.items[0])
        self.app.answer.insert(0, exam.paper.items[0].answers[0])
        self.app.submit()
        with connect() as db:
            self.assertEqual(english_history(db)[0]["score"], 0)
            self.assertEqual(len(history(db)), 2)

    def test_oral_time(self):
        from kit.agent import interpret
        self.app.begin(interpret("リスクの面接"))
        self.assertTrue(self.app.speech_clock.winfo_exists())
        self.app.rubric()
        self.assertFalse(self.app.speech_clock.winfo_exists())
        s = self.app.session
        s.spoken = s.started + 30
        self.app.submit(True)
        with connect() as db:
            self.assertEqual(history(db)[0]["seconds"], 30)

    def test_external_result(self):
        from kit.training.external import Results
        panel = Results(self.app, "TOEFL-6")
        panel.score.insert(0, "3.5")
        panel.goal.insert(0, "5")
        panel.save()
        self.assertIn("目標まで 1.5", self.cli("scores", "TOEFL-6"))
        self.assertNotIn("目標まで", self.cli("scores", "TOEFL-120"))

    def test_empty_week(self):
        from kit.training import week
        week.show(self.app)
        lines = [w["text"] for w in self.app.body.winfo_children() if "text" in w.keys()]
        self.assertEqual(sum("未測定" in line for line in lines), 4)

    def test_notebook(self):
        from kit.training import mistakes
        from kit.bank import lookup
        self.app.single(lookup("gram1"))
        self.app.answer.insert(0, "wrong")
        self.app.submit()
        with connect() as db:
            mistakes.classify(db, self.app.session.attempt, "english", "文法")
            self.assertEqual(mistakes.notebook(db)[0]["cause"], "文法")
        mistakes.show(self.app)
        retry = next(w for row in self.app.body.winfo_children() for w in row.winfo_children()
                     if "text" in w.keys() and w["text"] == "もう一度解く")
        retry.invoke()
        self.assertEqual(self.app.session.current.id, "gram1")

    def test_pause_and_reopen(self):
        from datetime import date, timedelta
        from kit.training import pause
        from kit.training.preferences import save_plan, Plan
        with connect() as db:
            save_plan(db, Plan(15, 0))
        app = self.app
        app.train()
        first = app.session.current
        app.answer.insert(0, first.answers[0])
        app.submit()
        remaining = app.session.remaining
        pause.save_and_leave(app)
        with connect() as db:
            self.assertIsNone(pause.checkpoint(db, date.today()+timedelta(days=1)))
            save_plan(db, Plan(5, 100))
        app.session = None
        pause.continue_drill(app)
        self.assertNotEqual(app.session.current.id, first.id)
        self.assertEqual(app.session.current.subject, "english")
        self.assertEqual((app.session.limit, app.session.total), (remaining, 1))
        with connect() as db:
            self.assertIsNone(pause.checkpoint(db, date.today()))

    def test_export_records(self):
        from unittest.mock import patch
        from kit.db import home
        from kit.commands.backup import export
        path = home() / "copy.sqlite3"
        with patch("tkinter.filedialog.asksaveasfilename", return_value=str(path)), \
                patch("tkinter.messagebox.showinfo") as saved, patch("tkinter.messagebox.showwarning") as warning:
            export(self.app)
            content = path.read_bytes()
            export(self.app)
            self.assertEqual(content, path.read_bytes())
            self.assertTrue(content.startswith(b"SQLite format"))
            saved.assert_called_once()
            warning.assert_called_once()

    def test_confident_miss_to_new_question(self):
        from datetime import date, timedelta
        from kit.bank import bank, lookup
        from kit.training.priority import review_queue
        from kit.training.select import transfer_results
        from kit.training.skills import skill
        app = self.app
        q = lookup("gram1")
        app.single(q)
        app.certainty.set("自信あり")
        app.rate()
        app.answer.insert(0, "incorrect")
        app.submit()
        with connect() as db:
            db.execute("UPDATE attempts SET day=?", (str(date.today()-timedelta(days=1)),))
        app.home()

        def find(prefix):
            return next(w for row in app.body.winfo_children() for w in row.winfo_children()
                        if "text" in w.keys() and w["text"].startswith(prefix))

        self.assertIn("1問", find("今日の重点復習")["text"])
        alerts = app.alerts
        alerts.settings()
        alerts.focused.set(True)
        alerts.save(True)
        alerts.show(test=True)
        self.assertIn("自信のあった誤答", alerts.pick[1])
        alerts.start()
        self.assertEqual(app.session.current, q)
        app.answer.insert(0, q.answers[0])
        app.submit()
        with connect() as db:
            self.assertEqual(review_queue(db, history(db), date.today(), bank()), {})
        find("初見類題へ").invoke()
        other = app.session.current
        self.assertNotEqual(other.id, q.id)
        self.assertEqual(skill(q.id, q.subject), skill(other.id, other.subject))
        self.assertIn("初見類題", app.session.reason)
        app.answer.insert(0, other.answers[0])
        app.submit()
        with connect() as db:
            self.assertEqual(transfer_results(history(db)), {other.id: True})
        app.home()
        self.assertIn("0問", find("今日の重点復習")["text"])

    def test_reopen_examples_and_run(self):
        from time import monotonic, sleep
        from unittest.mock import patch
        from kit.bank import lookup
        from kit.training import examples
        app = self.app
        app.single(lookup("code1"))
        e = app.editor
        e.custom_input()
        for data, expected in [("2 3 4", "6"), ("-8 1", "-8")]:
            e.stdin.delete("1.0", "end")
            e.stdin.insert("1.0", data)
            e.expected.delete("1.0", "end")
            e.expected.insert("1.0", expected)
            examples.remember(e)
        app.home()
        app.single(lookup("code1"))
        e = app.editor
        e.custom_input()
        first, second = e.casebox.winfo_children()
        second.winfo_children()[0].invoke()
        self.assertEqual(e.stdin.get("1.0", "end-1c"), "-8 1")
        self.assertEqual(e.expected.get("1.0", "end-1c"), "-8")
        self.assertFalse(e.running)
        e.code.insert("end", "print(sum(x for x in map(int,input().split()) if x%2 == 0))")
        with patch("kit.editor.messagebox.askokcancel", return_value=True):
            e.run("batch")
        stop = monotonic()+10
        while e.running and monotonic() < stop:
            self.root.update()
            sleep(.02)
        self.assertIn("2 / 2", e.result["text"])
        examples.forget(e)
        self.assertEqual(len(e.casebox.winfo_children()), 1)
        with connect() as db:
            self.assertEqual(examples.cases(db, "code1"), [("2 3 4", "6")])
            self.assertEqual(history(db), [])
        app.code_exam()
        app.editor.custom_input()
        self.assertFalse(hasattr(app.editor, "casebox"))

    def test_exam_unseen_answers_hidden(self):
        from kit.training.mini import MiniExam
        from kit.training.results import english_history
        exam = MiniExam(self.app)
        exam.field.insert(0, "wrong")
        exam.submit()
        exam.finish()
        lines = [w["text"] for w in self.app.body.winfo_children() if "text" in w.keys()]
        self.assertEqual(sum("正答　" in x for x in lines), 1)
        self.assertEqual(sum(x.startswith("未提出　") for x in lines), 7)
        with connect() as db:
            self.assertEqual(len(history(db)), 1)
            self.assertEqual(english_history(db)[0]["submitted"], 1)

    def test_research_speaking_shortcut(self):
        from kit.training import hub
        self.root.geometry("790x590")
        hub.show(self.app)
        self.root.update()
        shortcut = next(w for row in self.app.body.winfo_children() for w in row.winfo_children()
                        if "text" in w.keys() and w["text"] == "研究の口述")
        self.assertTrue(shortcut.winfo_ismapped())
        self.assertGreaterEqual(shortcut.winfo_width(), 74)
        shortcut.invoke()
        self.assertTrue(self.app.session.current.id.startswith("researchtalk"))
        self.app.rubric()
        self.assertFalse(self.app.speech_clock.winfo_exists())
        self.app.session.spoken = self.app.session.started + 65
        self.app.submit(True)
        with connect() as db:
            self.assertEqual(history(db)[0]["seconds"], 65)
        self.assertIn("自己評価", self.cli("history"))

    def test_hidden_skill_in_exam(self):
        self.app.code_exam()
        task = self.app.session.current
        header = self.app.body.winfo_children()[0]["text"]
        self.assertNotIn(task.id.upper(), header)
        self.assertIn("TEST", header)
        self.app.session.submitted = self.app.session.started + 5
        self.app.editor.finish(False)
        self.assertIn(task.id.upper(), self.app.body.winfo_children()[0]["text"])

    def test_unseen_report(self):
        from kit.training.proof import show
        from kit.bank import lookup
        self.app.single(lookup("gram1"))
        show(self.app)
        lines = [w["text"] for w in self.app.body.winfo_children() if "text" in w.keys()]
        self.assertIn("英語　0 / 1 問通過", lines)
        self.assertIn("初回未提出 1", lines)
        self.assertIn("実装　未測定", lines)

    def test_blind_code(self):
        from kit.training import blind, proof
        app = self.app
        blind.start(app, "code")
        q = app.session.current
        self.assertTrue(app.session.exam)
        app.session.submitted = app.session.opened + q.mins*60 + .02
        app.editor.finish(True)
        with connect() as db:
            self.assertEqual(history(db)[0]["mode"], "blind/code")
            self.assertEqual(proof.observations(db)[0][2], "時間超過")
        blind.start(app, "code")
        self.assertNotEqual(q.id, app.session.current.id)

    def test_blind_language(self):
        from kit.training import blind, proof
        app = self.app
        blind.start(app, "english")
        q = app.session.current
        app.certainty.set("勘")
        app.rate()
        app.answer.insert(0, q.answers[0])
        app.submit()
        with connect() as db:
            self.assertEqual(history(db)[0]["mode"], "blind/english")
            self.assertEqual(proof.observations(db)[0][2], "勘で正解")
        self.assertNotIn("ケース", app.body.winfo_children()[1]["text"])

    def test_capture_counterexample(self):
        from time import monotonic, sleep
        from unittest.mock import patch
        from kit.bank import lookup
        from kit.training.examples import remember, cases
        self.app.single(lookup("code1"))
        e = self.app.editor
        e.code.insert("end", "print(99999)")
        with patch("kit.editor.messagebox.askokcancel", return_value=True):
            e.run("stress")
        stop = monotonic()+10
        while e.running and monotonic() < stop:
            self.root.update()
            sleep(.02)
        e.capture.invoke()
        self.assertTrue(e.session.helped)
        remember(e)
        with connect() as db:
            self.assertEqual(cases(db, "code1"), [e.example])
            self.assertFalse(history(db))

    def test_find_bug(self):
        from kit.training import lab
        lab.show(self.app)
        e = lab.Exercise(self.app, "scan")
        e.data.insert(0, "-4 -7")
        e.guess.insert(0, "0")
        e.submit()
        self.assertIn("計算", e.notes.winfo_children()[0]["text"])
        e.guess.delete(0, "end")
        e.guess.insert(0, "-4")
        e.submit()
        self.assertIn("正しい出力 -4", e.notes.winfo_children()[0]["text"])
        with connect() as db:
            self.assertFalse(history(db))

    def test_reading_both_parts(self):
        from kit.training.reader import Reader, show
        show(self.app)
        view = Reader(self.app, "visit-1")
        view.answer.set("B")
        view.submit()
        self.assertFalse(view.done)
        self.assertIn("選んで", view.error["text"])
        view.line.set(2)
        view.submit()
        self.assertEqual(view.result, (True, False))

    def test_reading_explanation(self):
        from kit.training.reader import Reader
        view = Reader(self.app, "figures-1")
        view.answer.set("A")
        view.line.set(2)
        view.submit()
        lines = [w["text"] for w in self.app.body.winfo_children() if "text" in w.keys()]
        self.assertIn("根拠は正解。意味を再確認", lines)
        self.assertIn(view.item.feedback[0], lines)
        self.assertIn(view.item.lines[1], lines)
