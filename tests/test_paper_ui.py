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

    def test_totals(self):
        with connect() as db:
            papers.save(db, "A", "2025", "1", 1, 3)
            papers.save(db, "A", "2025", "1", 4, 5)
            papers.save(db, "A", "2025", "2", 1, 15)
            papers.save(db, "B", "2025", "2", 4, 4)
        papers.show(self.app)
        self.assertIn("A　2025　5/20 点　25.0%", self.labels())
        self.assertIn("B　2025　4/4 点　100.0%", self.labels())

    def test_retake(self):
        self.cli("papers", "A", "2024", "Q1", "1", "2")
        papers.show(self.app)
        self.click("解き直しを記録")
        self.assertEqual([w.get() for w in self.entries()][:5], ["A", "2024", "Q1", "", "2"])
        self.entries()[3].insert(0, "2")
        self.click("得点を記録")
        with connect() as db:
            self.assertEqual(len(papers.records(db)), 2)
        self.assertIn("A　2024　2/2 点　100.0%", self.labels())

    def test_timeline(self):
        self.cli("papers", "A", "2024", "Q1", "1", "2")
        self.cli("papers", "A", "2024", "Q1", "3", "4")
        papers.show(self.app)
        self.click("得点の推移")
        self.assertIn("初回比 +25.0ポイント", self.labels())
        self.click("過去問に戻る")
        self.assertEqual(self.entries()[0].get(), "A")

    def test_old_scores_and_time(self):
        self.cli("papers", "A", "2025", "2", "1", "3")
        with connect() as db:
            papers.save(db, "A", "2025", "2", 2, 3, minutes="18")
            with self.assertRaises(ValueError):
                papers.save(db, "A", "2025", "2", 3, 3, minutes="-1")
        self.cli("papers", "A", "2025", "2", "3", "3")
        papers.show(self.app)
        self.click("得点の推移")
        self.assertIn("所要時間 18分", self.labels())
        self.assertEqual(self.labels().count("所要時間 未記録"), 2)

    def test_cause(self):
        with connect() as db:
            papers.save(db, "A", "25", "2", 1, 3, cause="計算", memo="検算する")
            with self.assertRaises(ValueError):
                papers.save(db, "A", "25", "2", 1, 3, cause="不正")
        papers.show(self.app)
        self.click("得点の推移")
        self.assertIn("失点原因　計算", self.labels())
        self.assertIn("次に試すこと　検算する", self.labels())

    def test_due_dates(self):
        from datetime import date, timedelta
        start = date(2030, 1, 1)
        with connect() as db:
            for value in [4, 5, 8]:
                papers.save(db, "A", "25", str(value), value, 10, day=start)
            papers.save(db, "A", "25", "4", 10, 10, day=start+timedelta(days=2))
            rows = papers.records(db)
        for n, expected in [(1, ["4"]), (2, []), (3, ["5"]), (7, ["5", "8"])]:
            self.assertEqual([r["task"] for r in papers.due(rows, start+timedelta(days=n))], expected)

    def test_subject(self):
        with connect() as db:
            papers.save(db, "A", "2025", "2", 3, 8, subject="risk")
        papers.show(self.app)
        self.click("リスク評価を練習")
        self.assertIn("リスク評価", self.labels())

    def test_home(self):
        from datetime import date, timedelta
        with connect() as db:
            for school in ("A", "B"):
                papers.save(db, school, "2025", "1", 2, 5, day=date.today()-timedelta(days=1))
        self.app.home()
        self.click("過去問の復習　2件")
        self.click("解き直しを記録")
        self.entries()[3].insert(0, "5")
        self.click("得点を記録")
        self.app.home()
        self.click("過去問の復習　1件")
