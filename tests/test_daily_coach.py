import os
import unittest
from datetime import date, timedelta, datetime, time
from unittest.mock import patch

from kit.bank import lookup
from kit.db import connect
from kit.history import history, record
from kit.reminders import claim, configure, suggestion, targeted
from kit.training import coach, lab, readlog, proof
from kit.training.bugs import check
from kit.training.preferences import Plan, save_plan
from kit.training.reading import ITEMS
from tests.base import Case


class Daily(Case):
    day = date(2030, 1, 1)

    def test_week_boundaries(self):
        q = lookup("gram1")
        results = [(str(self.day-timedelta(days=d)), q, status) for d, status in
                   [(14, "通過"), (13, "誤答"), (7, "通過"), (6, "初回未提出"), (0, "通過"), (-1, "通過")]]
        now, prev = proof.weeks(results, self.day)
        self.assertEqual(now[2]["english"], {"初回未提出": 1, "通過": 1})
        self.assertEqual(prev[2]["english"], {"誤答": 1, "通過": 1})
        self.assertFalse(prev[2]["code"])

    def test_goals(self):
        with connect() as db:
            for d in (7, 6, 6, 0, -1):
                record(db, lookup("gram1"), True, day=self.day-timedelta(days=d))
            record(db, lookup("talk1"), True, mode="desktop/自己評価", day=self.day-timedelta(days=1))
            self.assertEqual(len(coach.week(db, self.day)["english"]), 2)
            coach.set_goals(db, 0, 7)
            for bad in (-1, 8, 1.1, "1"):
                with self.assertRaises(ValueError):
                    coach.set_goals(db, 4, bad)
        with connect() as db:
            self.assertEqual(coach.goals(db), {"code": 0, "english": 7})

    def test_drills(self):
        with connect() as db:
            configure(db, True, "20:00")
            self.assertEqual(coach.choose(db, self.day).kind, "blind")
            self.assertFalse(proof.observations(db))
            self.assertEqual(coach.choose(db, self.day, True).kind, "bug")
            lab.save(db, "scan", check("scan", "-1", "-1"), self.day)
            self.assertFalse(claim(db, datetime.combine(self.day, time(20))))
            targeted(db, True)
            self.assertEqual(suggestion(db, self.day)[0].subject, "english")
            self.assertEqual(coach.choose(db, self.day, True).kind, "reading")
            readlog.save(db, "visit-1", (True, False), self.day)
            self.assertIsNone(coach.choose(db, self.day))
            self.assertIsNone(suggestion(db, self.day))
            self.assertFalse(history(db))

    def test_allocation_and_review(self):
        with connect() as db:
            record(db, lookup("hash1"), False, mode="desktop/failed", day=self.day-timedelta(days=1))
            coach.set_goals(db, 0, 6)
            self.assertEqual(coach.choose(db, self.day).key, "hash1")
            self.assertEqual(coach.choose(db, self.day, True).key, "hash")
            save_plan(db, Plan(5, 0))
            self.assertEqual(coach.choose(db, self.day).kind, "reading")
            save_plan(db, Plan(5, 100))
            self.assertEqual(coach.choose(db, self.day).kind, "bug")

    def test_short_retry_next_day(self):
        with connect() as db:
            readlog.save(db, "scope-1", (True, False), self.day)
            tomorrow = self.day + timedelta(days=1)
            retry = coach.choose(db, tomorrow)
            self.assertEqual((retry.kind, retry.key), ("reading", "scope-1"))
            readlog.save(db, "scope-1", (True, True), tomorrow)
            lab.save(db, "hash", check("hash", "1 1", "1"), tomorrow)
            self.assertEqual(coach.choose(db, tomorrow+timedelta(days=1)).key, "hash")
            lab.save(db, "hash", check("hash", "2 2 2", "3"), tomorrow)
            self.assertEqual(coach.choose(db, tomorrow+timedelta(days=1)).kind, "blind")

    def test_trio(self):
        with connect() as db:
            for key in ("scope-1", "scope-2", "contrast-1"):
                readlog.save(db, key, (True, False), self.day)
            keys = readlog.trio(db, self.day+timedelta(days=1))
            self.assertEqual(keys[:2], ("scope-1", "contrast-1"))
            self.assertEqual(len({ITEMS[k].topic for k in keys}), 3)

    def test_doctor_checks(self):
        from kit.commands.doctor import training_checks
        self.assertIn("根拠付き読解", training_checks())
        with patch.dict(ITEMS, {}, clear=True), self.assertRaises(ValueError):
            training_checks()


def widgets(parent):
    for w in parent.winfo_children():
        yield w
        yield from widgets(w)


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class CoachUI(Case):
    def setUp(self):
        super().setUp()
        import tkinter as tk
        from kit.desktop import Desktop
        root = tk.Tk()
        self.addCleanup(root.destroy)
        self.app = Desktop(root)
        self.errors = []
        root.report_callback_exception = lambda *e: self.errors.append(e)
        root.update()

    def click(self, name, parent=None):
        for w in widgets(parent or self.app.body):
            if w.winfo_class() == "Button" and w["text"] == name:
                w.invoke()
                self.app.root.update()
                self.assertFalse(self.errors)
                return
        self.fail(name)

    def test_notification_to_tomorrow(self):
        with connect() as db:
            save_plan(db, Plan(10, 0))
        alerts = self.app.alerts
        alerts.show(test=True)
        self.click("今日のコーチ", alerts.popup)
        self.assertIsNone(alerts.popup)
        self.click("この1問を始める")
        q = self.app.session.current
        self.app.answer.insert(0, "incorrect answer")
        self.app.submit()
        self.click("今日のコーチ")
        with connect() as db:
            self.assertIsNone(coach.choose(db, date.today()))
            retry = coach.choose(db, date.today()+timedelta(days=1))
            self.assertEqual((retry.kind, retry.key), ("review", q.id))
        coach.launch(self.app, retry)
        self.assertFalse(self.app.session.exam)
        self.assertEqual(self.app.session.current, q)

    def test_read_three(self):
        with connect() as db:
            trio = readlog.trio(db)
        self.click("読解3問")
        for i, key in enumerate(trio):
            item = ITEMS[key]
            buttons = [w for w in widgets(self.app.body) if w.winfo_class() == "Radiobutton"]
            buttons["ABC".index(item.answer)].invoke()
            buttons[2+item.citation].invoke()
            self.click("答えと根拠を採点")
            if i < 2:
                self.click("次の文章へ")
        with connect() as db:
            self.assertEqual(len(readlog.rows(db)), 3)
        self.assertTrue(any("両方正解 3問" in str(w["text"]) for w in widgets(self.app.body) if "text" in w.keys()))
        self.click("今日のコーチ")
        self.click("5分でできる練習")
        self.click("この1問を始める")
        self.assertTrue(self.app.busy)
