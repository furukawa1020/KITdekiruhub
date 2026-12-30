from datetime import date, timedelta

from kit.db import connect
from kit.exam import parse, question
from kit.exam.pilot import Goal, plan
from kit.history import history, record
from tests.base import Case


class Pilot(Case):
    day = date.today()
    yesterday = day - timedelta(days=1)

    def setUp(self):
        super().setUp()
        self.db = self.enterContext(connect())

    def picks(self, **kw):
        return plan(self.db, self.day, Goal(**kw))

    def test_decision(self):
        pick = self.picks()[0]
        self.assertTrue(pick.reason)
        self.assertTrue(pick.topic.minutes)
        self.assertFalse(history(self.db))
        record(self.db, question(pick.qid), True, day=self.day)
        self.assertNotEqual(self.picks()[0].qid, pick.qid)

    def test_rest(self):
        from kit.commands.budget import set_time
        set_time(self.db, 0)
        self.assertFalse(self.picks())
        set_time(self.db, 5)
        record(self.db, question("v-x-calls-1"), True, seconds=180, day=self.day)
        self.assertFalse(self.picks())

    def test_target(self):
        from kit.commands.targets import save, paused
        from kit.commands.subjects import replace
        save(self.db, "A")
        replace(self.db, "A", {"risk": 7, "prob": 1})
        self.assertEqual(self.picks()[0].topic.subject, "risk")
        save(self.db, "A", str(self.yesterday))
        self.assertFalse(self.picks())
        paused(self.db)
        self.db.execute("INSERT INTO paused VALUES('A')")
        self.assertFalse(self.picks())

    def test_due(self):
        for success in [False, True]:
            q = question("v-x-net-4")
            record(self.db, q, success, success, day=self.yesterday)
            self.assertEqual(self.picks()[0].qid, q.id)
            self.assertIn("支援" if success else "誤答", self.picks()[0].reason)
        record(self.db, q, True, day=self.day)
        self.assertNotEqual(self.picks()[0].qid, q.id)

    def test_unseen(self):
        from kit.exam.timed import mark
        from kit.exam.plan import fresh
        picks = self.picks()
        first = question(picks[0].qid)
        mark(self.db, [first])
        self.assertNotEqual(question(self.picks()[0].qid).prompt, first.prompt)
        rows = []
        while other := fresh("onto", rows):
            rows.append({"qid": other.id})
        mark(self.db, [question(r["qid"]) for r in rows])
        self.assertNotIn("onto", [parse(p.qid)[0] for p in self.picks()])

    def test_time(self):
        for n in (0, -1, 1441, False):
            with self.assertRaises(ValueError):
                self.picks(minutes=n)
        self.assertFalse(self.picks(minutes=2))
        self.assertTrue(self.picks(minutes=3))

    def test_preview(self):
        items = self.picks(minutes=20)
        self.assertGreater(len(items), 1)
        self.assertLessEqual(sum(p.topic.minutes for p in items), 20)
        self.assertEqual(len(items), len({parse(p.qid)[0] for p in items}))
        self.assertTrue(all(p.reason for p in items))

    def test_changed_preview(self):
        from unittest.mock import Mock, patch
        from kit.exam import dashboard
        first = self.picks()[0]
        record(self.db, question(first.qid), True, day=self.day)
        app = Mock()
        with patch.object(dashboard, "show") as update:
            dashboard.start(app, self.day, Goal(), first)
            update.assert_called_once()
        app.single.assert_not_called()

    def test_replan(self):
        from kit.exam.pilot import Route
        s = Route(self.db, Goal(), self.picks()[0])
        q = s.advance(self.db)
        s.finish(self.db, q.answers[0])
        self.assertNotEqual(plan(self.db, self.day, s.next_goal())[0].qid, q.id)
        self.assertEqual(s.next_goal().minutes, 10 - q.mins)
        s.elapsed = 601
        self.assertIsNone(s.next_goal())

    def test_subject(self):
        self.assertEqual({p.topic.subject for p in self.picks(subject="prob")}, {"prob"})
        with self.assertRaises(ValueError):
            self.picks(subject="other")

    def test_reviews_only(self):
        self.assertFalse(self.picks(kind="review"))
        q = question("v-x-calls-7")
        record(self.db, q, False, day=self.yesterday)
        self.assertEqual([p.qid for p in self.picks(kind="review")], [q.id])

    def test_new_only(self):
        q = question("v-x-solve-0")
        record(self.db, q, False, day=self.yesterday)
        picks = self.picks(kind="new", subject="linear", minutes=30)
        self.assertTrue(picks)
        self.assertNotIn(q.prompt, [question(p.qid).prompt for p in picks])

    def test_defer(self):
        from kit.exam.pilot import defer
        first = self.picks()[0]
        defer(self.db, self.day, parse(first.qid)[0])
        self.assertNotIn(first, self.picks())
        self.assertIn(first, plan(self.db, self.day + timedelta(days=1)))
        self.assertFalse(history(self.db))

    def test_restore(self):
        from kit.exam.pilot import defer, holds, restore
        for key in ("solve", "taylor"):
            defer(self.db, self.day, key)
        restore(self.db, self.day, "solve")
        self.assertEqual(holds(self.db, self.day), {"taylor"})

    def test_day_off(self):
        from kit.exam.pilot import rest
        rest(self.db, self.day, True)
        self.assertFalse(self.picks())
        self.assertTrue(plan(self.db, self.day + timedelta(days=1)))
        rest(self.db, self.day, False)
        self.assertTrue(self.picks())

    def test_unanswered(self):
        from kit.exam.timed import Sheet
        sheet = Sheet(self.db, "custom", keys=["bayes"])
        sheet.finish()
        self.assertEqual(self.picks()[0].qid, sheet.items[0].id)
        self.assertIn("未提出", self.picks()[0].reason)
        self.assertNotIn(sheet.items[0].id, [p.qid for p in self.picks(kind="new")])
        record(self.db, sheet.items[0], True)
        self.assertNotIn(sheet.items[0].id, [p.qid for p in self.picks()])

    def test_same_day_recovery(self):
        q = question("v-x-power-3")
        for ok in (False, True):
            record(self.db, q, ok, day=self.yesterday)
        self.assertIn("再確認", self.picks()[0].reason)

    def test_repeat_days(self):
        a, b = question("v-x-calls-1"), question("v-x-net-1")
        for n in (4, 4, 4):
            record(self.db, a, False, day=self.day-timedelta(days=n))
        for n in (2, 1):
            record(self.db, b, False, day=self.day-timedelta(days=n))
        self.assertEqual(self.picks()[0].qid, b.id)
        self.assertIn("2日", self.picks()[0].reason)

    def test_transfer(self):
        q = question("v-x-project-3")
        record(self.db, q, False, day=self.yesterday)
        record(self.db, q, True, day=self.day)
        from kit.exam.pilot import followups
        self.assertIn("応用", followups(history(self.db))["project"])
        next_day = self.day + timedelta(days=1)
        pick = plan(self.db, next_day)[0]
        self.assertNotEqual(question(pick.qid).prompt, q.prompt)
        self.assertIn("応用", pick.reason)
        record(self.db, question(pick.qid), True, day=next_day)
        self.assertFalse(followups(history(self.db)))

    def test_speed(self):
        q = question("v-x-solve-3")
        record(self.db, q, True, seconds=181, day=self.yesterday)
        self.assertIn("181秒", self.picks()[0].reason)

    def test_guess(self):
        from kit.training.confidence import save
        aid = record(self.db, question("v-x-solve-0"), True, day=self.yesterday)
        save(self.db, aid, "勘")
        self.assertIn("勘", self.picks()[0].reason)

    def test_confident_error(self):
        from kit.training.confidence import save
        record(self.db, question("v-x-calls-0"), False, day=self.day-timedelta(days=5))
        aid = record(self.db, question("v-x-variance-0"), False, day=self.yesterday)
        save(self.db, aid, "自信あり")
        self.assertIn("自信あり", self.picks()[0].reason)

    def test_note_callback(self):
        from kit.exam import dashboard
        from kit.exam.pilot import Route
        from unittest.mock import patch, Mock
        session = Route(self.db, Goal(), self.picks()[0])
        session.advance(self.db)
        session.finish(self.db, "99999")
        with patch("kit.desktop.frame"), patch("kit.desktop.button") as btn, patch("kit.desktop.label"):
            dashboard.follow(Mock(), None, session, False)
            edit = next(a.args[2] for a in btn.call_args_list if a.args[1] == "失点の原因を記録")
            with patch("kit.exam.notebook.edit") as note:
                edit()
                self.assertEqual(note.call_args.args[1], session.problem.id)

    def test_cause(self):
        from kit.exam.notebook import notes
        notes(self.db)
        q = question("v-x-variance-0")
        record(self.db, q, False, day=self.yesterday)
        self.db.execute("INSERT INTO numeric_notes VALUES(?,?,?)", (q.id, "計算ミス", "private"))
        reason = self.picks()[0].reason
        self.assertIn("符号", reason)
        self.assertNotIn("private", reason)

    def test_resume(self):
        from kit.exam.pilot import Route, resume, pending
        goal = Goal(5, "risk", "new")
        s = Route(self.db, goal, plan(self.db, self.day, goal)[0])
        q = s.advance(self.db)
        self.db.commit()
        with connect() as db:
            again = resume(db, s.number)
            self.assertEqual(again.goal, goal)
            self.assertEqual(again.advance(db), q)
            self.assertFalse(pending(db, self.day + timedelta(days=1)))
            again.finish(db, q.answers[0])
        self.assertFalse(pending(self.db, self.day))

    def test_hint(self):
        from kit.exam.pilot import Route, resume
        s = Route(self.db, Goal(), self.picks()[0])
        q = s.advance(self.db)
        s.mark_hint(self.db)
        again = resume(self.db, s.number)
        again.advance(self.db)
        self.assertTrue(again.helped)
        again.finish(self.db, q.answers[0])
        self.assertTrue(history(self.db)[0]["helped"])

    def test_concurrent(self):
        from kit.exam.pilot import Route, resume
        one = Route(self.db, Goal(), self.picks()[0])
        q = one.advance(self.db)
        self.db.commit()
        with connect() as db:
            two = resume(db, one.number)
            two.advance(db)
            db.commit()
            one.mark_hint(self.db)
            self.db.commit()
            two.finish(db, q.answers[0])
        with self.assertRaises(ValueError):
            one.finish(self.db, q.answers[0])
        self.assertEqual(len(history(self.db)), 1)
        self.assertTrue(history(self.db)[0]["helped"])

    def test_reason_for_stop(self):
        from kit.exam.pilot import explain_stop
        self.assertIn("最低", explain_stop(self.db, self.day, Goal(1)))
        self.assertIn("期日", explain_stop(self.db, self.day, Goal(kind="review")))

    def test_countdown(self):
        from kit.exam.snapshot import countdown
        from kit.commands.targets import save
        save(self.db, "A", str(self.yesterday))
        save(self.db, "B", str(self.day))
        save(self.db, "C")
        self.assertEqual(countdown(self.db, self.day), [("B", "本日"), ("C", "日程未定")])

    def test_balance(self):
        from kit.exam.snapshot import balance
        for n in (0, 6, 7):
            record(self.db, question("v-x-loss-0"), True, seconds=120,
                   day=self.day - timedelta(days=n))
        data = balance(self.db, self.day)
        self.assertEqual(sum(r[2] for r in data), 4)
        self.assertAlmostEqual(sum(r[3] for r in data), 0)
        self.assertEqual(data[-1][0], "risk")

    def test_weekly_first(self):
        from kit.exam.snapshot import first_attempts
        q = question("v-x-onto-2")
        for n in (7, 0):
            record(self.db, q, True, day=self.day-timedelta(days=n))
        self.assertEqual(first_attempts(self.db, self.day), ["未測定", "1/1"])

    def test_recovery(self):
        from kit.exam.snapshot import recoveries
        q = question("v-x-net-1")
        for ok in (False, True):
            record(self.db, q, ok, day=self.yesterday)
        self.assertEqual(recoveries(self.db, self.day), (0, 1))
        record(self.db, q, True, day=self.day)
        self.assertEqual(recoveries(self.db, self.day), (1, 0))

    def test_daily_balance(self):
        options = self.picks(minutes=10)
        self.assertEqual(len({p.topic.subject for p in options}), len(options))
        record(self.db, question(options[0].qid), True, seconds=180, day=self.day)
        self.assertNotEqual(self.picks()[0].topic.subject, options[0].topic.subject)

    def test_untried(self):
        from kit.exam.snapshot import untried
        goal = Goal(3, "risk")
        candidates = untried(self.db, self.day, goal)
        self.assertTrue(candidates)
        self.assertTrue(all(p.topic.minutes == 3 and p.topic.subject == "risk" for p in candidates))
        record(self.db, question(candidates[0].qid), False, day=self.yesterday)
        self.assertNotIn(candidates[0], untried(self.db, self.day, goal))

    def test_forecast(self):
        from kit.exam.snapshot import forecast
        from kit.commands.budget import set_time
        set_time(self.db, 0)
        q = question("v-x-net-2")
        record(self.db, q, False, day=self.day-timedelta(days=4))
        record(self.db, question("v-x-solve-2"), True, day=self.day)
        week = forecast(self.db, self.day)
        self.assertEqual(len(week), 7)
        self.assertEqual(week[0][1:], (1, q.mins, 0))
        self.assertEqual(week[2][1], 1)

    def test_calendar(self):
        from kit.exam.snapshot import calendar
        from kit.commands.targets import save
        save(self.db, "private")
        record(self.db, question("v-x-bayes-0"), False, day=self.day)
        text = calendar(self.db, self.day)
        self.assertEqual(text.count("BEGIN:VEVENT"), 1)
        self.assertNotIn("private", text)
        self.assertNotIn("bayes", text)
        self.assertIn(f"DATE:{self.day+timedelta(days=1):%Y%m%d}", text)

    def test_popup(self):
        from kit.alerts import Alerts
        from unittest.mock import Mock, patch
        popup = Mock()
        with patch("kit.exam.dashboard.show") as show:
            popup.app.busy = True
            Alerts.exam_plan(popup)
            show.assert_not_called()
            popup.app.busy = False
            Alerts.exam_plan(popup)
            show.assert_called_once_with(popup.app)

    def test_agent_notification(self):
        from kit.reminders import configure, exam_only, claim
        from kit.exam.pilot import rest
        from datetime import datetime, time
        configure(self.db, True, "19:00")
        record(self.db, question("v-x-loss-1"), True, day=self.day)
        now = datetime.combine(self.day, time(19))
        self.assertFalse(claim(self.db, now))
        exam_only(self.db, True)
        rest(self.db, self.day, True)
        self.assertFalse(claim(self.db, now))
        rest(self.db, self.day, False)
        self.assertTrue(claim(self.db, now))
        self.assertFalse(claim(self.db, now))

    def test_message(self):
        from kit.exam.pilot import interpret_goal
        self.assertEqual(interpret_goal("院試の確率を１０分復習"), Goal(10, "prob", "review"))
        self.assertIsNone(interpret_goal("ベイズ"))
        self.assertIsNone(interpret_goal("院試のベイズ"))
        self.assertIsNone(interpret_goal("院試の面接"))
        for bad in ("院試 復習と初見", "院試 -1分", "院試 1.5分", "院試 確率と線形"):
            with self.assertRaises(ValueError):
                interpret_goal(bad)

    def test_combined_tracks_cover_all_subjects(self):
        from kit.commands.profiles import apply
        from kit.exam.pilot import shares
        for profile in ("tsukuba", "tokyo", "risk"):
            apply(self.db, profile)
        seen = set()
        for i in range(10):
            today = self.day + timedelta(days=i)
            remaining = 20
            while remaining >= 3 and (items := plan(self.db, today, Goal(remaining))):
                q = question(items[0].qid)
                seen.add(q.subject)
                record(self.db, q, True, seconds=q.mins*60, day=today)
                remaining -= q.mins
        self.assertEqual(seen, set(shares(self.db, self.day)))

    def test_summary(self):
        from kit.exam.snapshot import today
        q = question("v-x-fit-1")
        for ok, helped in ((True, True), (True, False), (False, True)):
            record(self.db, q, ok, helped, 12, "desktop/院試Agent", self.day)
        record(self.db, q, True, day=self.day)
        self.assertEqual(today(self.db, self.day), (1, 1, 1, 36))
