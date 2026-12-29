import os
import unittest
from datetime import date, timedelta

from kit.db import connect
from kit.exam import notebook as notes, question
from kit.history import record
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class Notebook(Window):
    def record(self, key="solve", ok=False, helped=False, ago=0, seconds=32):
        q = question(f"v-x-{key}-1")
        with connect() as db:
            record(db, q, ok, helped, seconds, day=date.today()-timedelta(days=ago))
        return q

    def test_collect(self):
        self.record()
        self.record()
        self.record("power", True, True)
        self.record("cache", True)
        self.app.progress()
        self.click("数値問題の復習ノート")
        self.assertIn("対象　2問", self.labels())
        self.assertFalse(any("直接マップ" in x for x in self.labels()))

    def test_blank(self):
        q = self.record()
        notes.show(self.app)
        self.assertNotIn(q.why,self.labels())
        self.click("白紙から再挑戦")
        self.assertEqual(self.app.session.current,q)
        self.assertEqual(self.app.answer.get(),"")

    def test_retention(self):
        self.record(ago=2)
        self.record(ok=True, ago=2)
        self.record("cache", ago=1)
        self.record("cache", True)
        notes.show(self.app)
        self.assertTrue(any("仮合格" in x for x in self.labels() if "連立方程式" in x))
        self.click("定着した問題　1問")
        self.assertTrue(any("直接マップ" in x for x in self.labels()))
        self.record("cache", True, True)
        notes.show(self.app)
        self.assertIn("対象　2問", self.labels())
