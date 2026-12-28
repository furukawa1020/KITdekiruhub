import os
import unittest

from kit.db import connect
from kit.exam import TOPICS, worked
from kit.history import history
from kit.commands.subjects import SUBJECTS
from tests.base import Case
from tests.test_daily_coach import widgets


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class PracticeUI(Case):
    def setUp(self):
        super().setUp()
        import tkinter as tk
        from kit.desktop import Desktop
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = Desktop(self.root)
        self.errors = []
        self.root.report_callback_exception = lambda *e: self.errors.append(e)
        self.root.update()

    def click(self, text):
        for w in widgets(self.app.body):
            if w.winfo_class() == "Button" and w["text"] == text:
                w.invoke()
                self.root.update()
                self.assertFalse(self.errors)
                return
        self.fail(text)

    def labels(self):
        return [w["text"] for w in widgets(self.app.body) if w.winfo_class() == "Label"]

    def test_browser(self):
        for key, t in TOPICS.items():
            with self.subTest(key=key):
                self.app.home()
                self.click("院試の数値演習")
                self.click(SUBJECTS[t.subject])
                self.click(f"{t.title}　約{t.minutes}分")
                q = self.app.session.current
                self.assertEqual(q.id, f"v-x-{key}-0")
                self.app.answer.insert(0, q.answers[0])
                self.click("採点する")
                self.assertIn("正解です。", self.labels())
        with connect() as db:
            self.assertEqual(len(history(db)), len(TOPICS))

    def test_hints_and_retry(self):
        self.click("院試の数値演習")
        self.click("確率統計")
        self.click("ベイズの定理　約4分")
        original = self.app.session.current
        w = worked(original.id)
        self.click("ヒント")
        self.assertTrue(self.app.session.helped)
        self.click("次のヒント")
        self.assertIn("立式　"+w.equation, self.labels())
        value, tip = w.traps[0]
        self.app.answer.insert(0, str(value))
        self.click("採点する")
        self.assertIn(tip, self.labels())
        self.click("数値を変えて解く")
        self.assertNotEqual(original.prompt, self.app.session.current.prompt)
        self.assertFalse(self.app.session.helped)
        self.app.home()
        self.click("院試の数値演習")
        self.click("番号で開く")
        field = next(w for w in widgets(self.app.body) if w.winfo_class() == "Entry")
        field.insert(0, original.id.upper())
        self.click("番号で開く")
        self.assertEqual(original, self.app.session.current)
        with connect() as db:
            self.assertEqual(history(db)[0]["helped"], 1)

    def test_preview_resume_recap(self):
        from kit.exam.session import pending
        from datetime import date
        self.click("院試の数値演習")
        self.click("10分")
        with connect() as db:
            self.assertFalse(pending(db, date.today()))
            self.assertFalse(history(db))
        self.assertFalse(any("v-x-" in text for text in self.labels()))
        self.click("選び直す")
        self.click("10分")
        self.click("このセットを始める")
        s = self.app.session
        self.app.answer.insert(0,s.current.answers[0])
        self.click("採点する")
        self.click("次の問題へ")
        q = s.current
        self.click("ヒント")
        self.click("中断して保存")
        self.click(f"続きから　10分セット #{s.run}　残り{len(s.items)-1}問")
        self.assertEqual(self.app.session.current, q)
        self.assertTrue(self.app.session.helped)
        self.app.answer.insert(0,q.answers[0])
        self.click("採点する")
        self.click("次の問題へ")
        self.app.answer.insert(0,"-98765")
        self.click("採点する")
        self.click("セットの結果")
        self.assertIn("自力正解 1問　支援ありで正解 1問　誤答 1問", self.labels())
        self.click("白紙から解き直す")
        self.assertEqual(self.app.session.current,q)
        self.assertEqual(self.app.answer.get(), "")
        self.app.progress()
        self.click("院試の記録")
        self.assertTrue(any("応用 未測定" in text for text in self.labels()))
        self.click("復習問題を開く")
        self.assertTrue(self.app.session.current.id.startswith("v-x-"))

    def test_direct_from_home(self):
        self.app.message.insert(0, "復旧曲線を1問")
        self.click("これで始める")
        self.assertTrue(self.app.session.current.id.startswith("v-x-recovery-"))
