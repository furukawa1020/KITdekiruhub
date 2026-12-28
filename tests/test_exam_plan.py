from datetime import date, timedelta

from kit.agent import Request, Session
from kit.bank import lookup
from kit.commands.profiles import apply, TRACKS
from kit.commands.subjects import replace
from kit.commands.targets import paused, save
from kit.db import connect
from kit.exam import TOPICS, parse, question
from kit.exam.plan import match_topic, propose, report
from kit.exam.session import create, pending, Practice
from kit.history import history, record
from kit.training.pause import checkpoint
from tests.base import Case


class Plan(Case):
    day = date(2031, 1, 1)

    def test_exam_profiles(self):
        with connect() as db:
            apply(db, "risk")
            self.assertEqual({p.topic.subject for p in propose(db,self.day,20)}, {"risk"})
            apply(db, "tokyo")
            paused(db)
            db.execute("INSERT INTO paused VALUES(?)", (TRACKS["risk"][0],))
            subjects = {p.topic.subject for p in propose(db,self.day,20)}
            self.assertNotIn("risk", subjects)
            self.assertIn("linear", subjects)
            save(db, TRACKS["tokyo"][0], "2030-12-31")
            self.assertEqual(propose(db,self.day,20), [])
            db.execute("INSERT INTO paused VALUES(?)", (TRACKS["tokyo"][0],))
            self.assertEqual(propose(db,self.day,20), [])

    def test_deadlines_and_custom_weight(self):
        with connect() as db:
            for name, subject, exam in [("one","risk","2031-02-01"),("two","linear","2031-01-01")]:
                save(db, name, exam)
                replace(db, name, {subject: 1})
            self.assertEqual(propose(db,self.day,5)[0].topic.subject, "linear")
            self.assertEqual(propose(db,self.day+timedelta(days=1),5)[0].topic.subject, "risk")
            replace(db, "one", {"algo": 60, "prob": 1})
            self.assertEqual(propose(db,self.day+timedelta(days=1),5)[0].topic.subject, "algo")

    def test_within_budget_and_no_repeats(self):
        with connect() as db:
            for minutes in [5, 10, 20]:
                picks = propose(db, self.day, minutes)
                self.assertTrue(picks)
                self.assertLessEqual(sum(p.topic.minutes for p in picks), minutes)
                self.assertEqual(len(picks), len({parse(p.qid)[0] for p in picks}))
            with self.assertRaises(ValueError):
                propose(db, self.day, 0)
            self.assertFalse(history(db))
            q = question(picks[0].qid)
            record(db, q, False, day=self.day)
            self.assertNotIn(picks[0].topic, [p.topic for p in propose(db, self.day, 20)])

    def test_priority_and_regular_review(self):
        with connect() as db:
            old = self.day - timedelta(days=1)
            q = question("v-x-bayes-8")
            record(db, q, False, day=old)
            record(db, question("v-x-leaves-1"), True, day=old-timedelta(days=2))
            first = propose(db,self.day,5)[0]
            self.assertEqual(first.qid, q.id)
            self.assertIn("誤答", first.reason)
            session = Session(db, Request(focus="prob", review=True), day=self.day)
            self.assertEqual(session.advance(db), q)
            self.assertTrue(session.finish(db, q.answers[0])[0])
            self.assertNotIn(q.id, {p.qid for p in propose(db, self.day, 20)})
            self.assertIn(q.id, {p.qid for p in propose(db, self.day+timedelta(days=2), 20)})

    def test_helped(self):
        with connect() as db:
            q = question("v-x-recovery-2")
            record(db, q, True, helped=True, day=self.day-timedelta(days=1))
            first = propose(db,self.day,5)[0]
            self.assertEqual(first.qid, q.id)
            self.assertIn("支援", first.reason)

    def test_no_same_day_transfer(self):
        with connect() as db:
            q = question("v-x-bayes-0")
            record(db, q, False, day=self.day)
            record(db, q, True, day=self.day)
            record(db, question("v-x-bayes-1"), True, day=self.day)
            tomorrow = self.day+timedelta(days=1)
            record(db, q, True, day=tomorrow)
            record(db, question("v-x-bayes-2"), True, day=tomorrow)
            record(db, question("v-x-bayes-3"), True, day=tomorrow)
            record(db, lookup("v-prob-3"), False, day=tomorrow)
            now = report(history(db), self.day)["bayes"]
            self.assertEqual((now.first, now.passed, now.recovered, now.transfers), (2,1,0,0))
            later = report(history(db), tomorrow)["bayes"]
            self.assertEqual((later.first, later.passed, later.recovered, later.transfers, later.succeeded),
                             (4, 3, 1, 1, 1))
            self.assertEqual(later.unresolved, 0)

    def test_repeat_prompt_is_not_transfer(self):
        with connect() as db:
            q = question("v-x-onto-0")
            other = next(question(f"v-x-onto-{i}") for i in range(1,100)
                         if question(f"v-x-onto-{i}").prompt == q.prompt)
            record(db, q, False, day=self.day-timedelta(days=2))
            record(db, other, True, helped=True, day=self.day-timedelta(days=1))
            record(db, other, True, day=self.day)
            status = report(history(db), self.day)["onto"]
            self.assertEqual((status.first, status.transfers, status.recovered), (1,0,1))

    def test_keywords(self):
        for key, topic in TOPICS.items():
            self.assertEqual(match_topic(topic.title), key)
        for text, key in [("ＬＲＵをやりたい", "lru"), ("ベイズを1問", "bayes"),
                          ("固有値", "power"), ("復旧曲線", "recovery")]:
            self.assertEqual(match_topic(text), key)
        for text in ("English", "listen", "リスクの面接で見逃し", "数学を1問"):
            self.assertIsNone(match_topic(text))
        with self.assertRaises(ValueError):
            match_topic("固有値とベイズ")

    def test_resume_without_duplication(self):
        with connect() as db:
            picks = propose(db,self.day,10)
            run = create(db,self.day,10,picks)
            s = Practice(db, run, self.day)
            q = s.advance(db)
            s.finish(db, q.answers[0])
            second = s.advance(db)
            s.mark_hint(db)
        with connect() as db:
            self.assertIsNone(checkpoint(db,self.day))
            self.assertEqual(pending(db,self.day), {run: (10,len(picks)-1)})
            self.assertFalse(pending(db,self.day+timedelta(days=1)))
            with self.assertRaises(ValueError):
                Practice(db,run,self.day+timedelta(days=1))
            s = Practice(db,run,self.day)
            self.assertEqual(s.advance(db), second)
            self.assertTrue(s.helped)
            s.finish(db, second.answers[0])
            while s.advance(db):
                s.finish(db,"-9999")
            self.assertFalse(pending(db,self.day))
            self.assertEqual(len(history(db)), len(picks))
            self.assertEqual(s.passed, 1)
            self.assertEqual([r["helped"] for r in history(db)][:2], [0,1])

    def test_identical_preview_reuses_unfinished_set(self):
        with connect() as db:
            picks = propose(db, self.day, 10)
            first = create(db, self.day, 10, picks)
            s = Practice(db, first, self.day)
            s.advance(db)
            s.mark_hint(db)
        with connect() as db:
            self.assertEqual(create(db, self.day, 10, picks), first)
            self.assertEqual(len(pending(db, self.day)), 1)
            s = Practice(db, first, self.day)
            s.advance(db)
            self.assertTrue(s.helped)

    def test_two_windows_share_help_and_reject_second_submit(self):
        with connect() as db:
            run = create(db,self.day,5,propose(db,self.day,5))
            first = Practice(db,run,self.day)
            other = Practice(db,run,self.day)
            q = first.advance(db)
            self.assertEqual(other.advance(db), q)
            first.mark_hint(db)
            other.finish(db,q.answers[0])
            with self.assertRaises(ValueError):
                first.finish(db,q.answers[0])
            self.assertEqual(len(history(db)), 1)
            self.assertTrue(history(db)[0]["helped"])
