import os
import unittest

from kit.db import connect
from kit.exam import timed
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class TimedUI(Window):

    def test_math(self):
        self.click("院試の数値演習")
        self.click("院試ミニ模試")
        self.click("数学　15分・3問")
        self.assertTrue(self.app.busy)
        self.assertFalse(any("正答" in x for x in self.labels()))
        self.entries()[0].insert(0, "999999")
        self.click("次の設問")
        self.click("全問を提出")
        self.assertIn("数学　0 / 3 問正解", self.labels())
        self.assertIn("未提出 2問", self.labels())
        self.assertFalse(self.app.busy)

    def test_info(self):
        view = timed.Exam(self.app, "info")
        self.assertEqual([q.subject for q in view.sheet.items], ["logic", "trace", "algo", "systems"])
        for i, q in enumerate(view.sheet.items):
            view.field.insert(0, q.answers[0])
            if i < 3:
                self.click("次の設問")
        self.click("全問を提出")
        self.assertEqual(view.sheet.score, 4)

    def test_risk(self):
        from kit.exam import parse
        view = timed.Exam(self.app, "risk")
        self.assertEqual([parse(q.id)[0] for q in view.sheet.items], ["loss", "recovery", "redundancy"])
        view.field.insert(0, "10000")
        self.click("全問を提出")
        self.assertIn(view.sheet.items[0].why, self.labels())
        self.assertNotIn(view.sheet.items[1].why, self.labels())
