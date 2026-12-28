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

    def test_timeout(self):
        now = [0.0]
        view = timed.Exam(self.app, "math", now=lambda: now[0])
        q = view.sheet.items[0]
        view.field.insert(0, q.answers[0])
        now[0] = view.sheet.limit
        view.field.insert("end", "9")
        self.root.after(450, self.root.quit)
        self.root.mainloop()
        self.assertTrue(view.sheet.closed)
        self.assertEqual(view.sheet.answers[0], q.answers[0])
        self.assertEqual(view.sheet.score, 1)
        self.assertFalse(self.errors)
        other = timed.Exam(self.app, "risk", now=lambda: now[0])
        self.app.home()
        now[0] += 900
        self.root.after(350, self.root.quit)
        self.root.mainloop()
        self.assertFalse(other.sheet.closed)
        self.assertFalse(self.errors)

    def test_release_sheet_on_exit(self):
        import gc
        import weakref
        for submit in (False, True):
            view = timed.Exam(self.app, "math")
            view.field.insert(0, "42")
            view.goto(1)
            ref = weakref.ref(view)
            if submit:
                view.finish()
            self.app.home()
            self.root.update()
            del view
            gc.collect()
            self.assertIsNone(ref())
            self.assertFalse(self.errors)

    def test_navigate(self):
        view = timed.Exam(self.app, "math")
        view.field.insert(0, "3/7")
        self.click("問3")
        self.assertIn("解答済み 1 / 3 問", self.labels())
        self.click("前の設問")
        view.field.insert(0, "-2")
        self.click("前の設問")
        self.assertEqual(view.field.get(), "3/7")
        view.field.delete(0, "end")
        self.assertIn("解答済み 1 / 3 問", self.labels())
        self.click("問2")
        self.assertEqual(view.field.get(), "-2")

    def test_flags(self):
        view = timed.Exam(self.app, "info")
        view.field.insert(0, "23")
        self.click("見直しに追加")
        self.click("問4")
        self.click("見直しに追加")
        self.click("★問1")
        self.assertEqual(view.field.get(), "23")
        self.click("見直しを解除")
        self.assertEqual(view.sheet.flags, {3})
        self.click("★問4")
        self.assertEqual(view.sheet.index, 3)

    def test_atomic_grading(self):
        from unittest.mock import patch
        now = [0]
        view = timed.Exam(self.app, "math", now=lambda: now[0])
        view.field.insert(0, view.sheet.items[0].answers[0])
        now[0] += 14
        self.click("次の設問")
        view.field.insert(0, "-999999")
        now[0] += 7
        self.click("次の設問")
        with patch("kit.exam.timed.insert_attempt", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            view.sheet.finish()
        with connect() as db:
            self.assertFalse(timed.exams(db))
            self.assertFalse(timed.history(db))
        view.finish()
        view.finish()
        with self.assertRaises(ValueError):
            view.sheet.finish()
        with connect() as db:
            self.assertEqual([(r["ok"],r["seconds"]) for r in timed.history(db)], [(1,14),(0,7)])
            self.assertEqual([(r["score"],r["total"],r["submitted"]) for r in timed.exams(db)], [(1,3,2)])

    def test_exposure(self):
        from datetime import date, timedelta
        from kit.history import record
        from kit.exam import parse
        view = timed.Exam(self.app, "risk")
        first = view.sheet.items
        self.app.home()
        with connect() as db:
            new = timed.select(db, "risk")
            self.assertNotEqual(first[0].prompt, new[0].prompt)
            self.assertEqual(first[1], new[1])
            self.assertFalse(timed.history(db))
            old = timed.question("v-x-power-0")
            record(db, old, False, day=date.today()-timedelta(days=1))
            q = timed.select(db, "math")[0]
            self.assertEqual(parse(q.id)[0], "power")
            self.assertNotEqual(q.prompt, old.prompt)

    def test_retry(self):
        view = timed.Exam(self.app, "risk")
        original = view.sheet.items[1]
        self.click("全問を提出")
        self.click("問2を白紙から解く")
        self.assertEqual(self.app.session.current, original)
        self.assertEqual(self.app.answer.get(), "")
        self.app.answer.insert(0, original.answers[0])
        self.click("採点する")
        with connect() as db:
            self.assertEqual(len(timed.history(db)), 1)
            self.assertEqual(timed.exams(db)[0]["score"], 0)

    def test_trends(self):
        for group in ("math", "risk", "math"):
            view = timed.Exam(self.app, group, now=lambda: 0)
            if group == "math" and len(timed_entries()) > 0:
                view.field.insert(0, view.sheet.items[0].answers[0])
            self.click("全問を提出")
        self.app.progress()
        self.click("院試模試の記録")
        self.assertEqual([d for r, d in timed.trends(timed_entries())], [None, None, 1])
        self.click("数学")
        self.assertIn("前回比 +1問　未提出 2問　0分00秒", self.labels())
        self.click("情報基礎")
        self.assertIn("まだこの条件の記録はありません。", self.labels())
        self.click("すべて")
        self.assertEqual(len([s for s in self.labels() if "問正解" in s]), 3)


def timed_entries():
    with connect() as db:
        return timed.exams(db)
