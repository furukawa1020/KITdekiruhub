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
