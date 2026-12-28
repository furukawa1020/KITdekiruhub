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
            self.assertEqual(len(history(db)), 24)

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
