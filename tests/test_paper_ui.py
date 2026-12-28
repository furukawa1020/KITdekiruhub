import os
import unittest

from kit.db import connect
from kit.exam import papers
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class Papers(Window):

    def test_save_and_validate(self):
        self.app.progress()
        self.click("過去問の記録")
        self.click("得点を記録")
        self.assertIn("大学・年度・大問を入力してください。", self.labels())
        for w, text in zip(self.entries(), ("A", "2025", "Q2", "6", "5")):
            w.insert(0, text)
        self.click("得点を記録")
        with connect() as db:
            self.assertEqual(papers.records(db), [])
        self.entries()[3].delete(0, "end")
        self.entries()[3].insert(0, "4")
        self.click("得点を記録")
        self.assertIn("4/5", self.cli("papers", "A"))

    def test_school(self):
        self.cli("papers", "A", "2024", "Q1", "1", "2")
        self.cli("papers", "B", "2024", "Q1", "2", "2")
        self.cli("target", "C")
        papers.show(self.app)
        self.click("A")
        self.assertIn("A　2024　Q1　1/2 点", self.labels())
        self.assertNotIn("B　2024　Q1　2/2 点", self.labels())
        self.click("C")
        self.assertEqual(self.entries()[0].get(), "C")
