from kit.bank import bank, lookup
from kit.training.skills import by_skill, name, skill
from tests.base import Case


class Training(Case):
    def test_category(self):
        groups = by_skill(bank().values())
        self.assertIn(lookup("code2"), groups["hash"])
        self.assertIn(lookup("warm2"), groups["grammar"])
        self.assertEqual(name(skill("own", "english")), "英語")

    def test_first_answer(self):
        from kit.training.metrics import breakdown
        from kit.db import connect
        from kit.history import record, history
        with connect() as db:
            for value in [False, True, True]:
                record(db, lookup("warm2"), value)
            record(db, lookup("gram1"), True, True)
            record(db, lookup("talk1"), True, mode="practice/自己評価")
            scores = breakdown(history(db))
        self.assertEqual(scores["grammar"].fresh, 2)
        self.assertEqual(scores["grammar"].unaided, 0)
        self.assertEqual(scores["grammar"].repeats, 2)
        self.assertEqual(scores["talk"].self_rated, 1)

    def test_delayed(self):
        from datetime import date, timedelta
        from kit.training.metrics import pending, recovery
        from kit.db import connect
        from kit.history import record, history
        q = lookup("warm2")
        now = date.today()
        with connect() as db:
            record(db, q, False, day=now-timedelta(days=1))
            record(db, q, True, day=now-timedelta(days=1))
            self.assertEqual(pending(history(db), now), {"warm2"})
            record(db, q, True, day=now)
            self.assertEqual(recovery(history(db))["warm2"][1], str(now))
            record(db, q, False)
            self.assertIsNone(recovery(history(db))["warm2"][1])

    def test_transfer(self):
        from kit.training.select import sibling, transfer_results
        from kit.db import connect
        from kit.history import history, record
        with connect() as db:
            q = lookup("warm2")
            record(db, q, False)
            new = sibling(q, history(db), 3)
            self.assertNotEqual(q.id, new.id)
            self.assertIsNone(sibling(q, history(db), 0))
            record(db, q, True)
            record(db, new, True)
            self.assertEqual(transfer_results(history(db)), {new.id: True})

    def test_diagnosis(self):
        from kit.training.select import diagnosis
        picked = diagnosis([], 12)
        self.assertEqual({q.subject for q in picked}, {"english", "code"})
        self.assertLessEqual(sum(q.mins for q in picked), 12)
        self.assertEqual(len(set(skill(q.id, q.subject) for q in picked)), len(picked))
        self.assertNotIn(picked[0], diagnosis([], 12, [picked[0].id]))

    def test_balanced(self):
        from datetime import date
        from kit.db import connect
        from kit.training.select import daily
        self.cli("profile", "risk")
        with connect() as db:
            items = [q for q, reason in daily(db, date.today(), 15)]
            self.assertEqual({q.subject for q in items}, {"code", "english"})
            self.assertLessEqual(sum(q.mins for q in items), 15)
            self.assertEqual([], daily(db, date.today(), 0))

    def test_confidence(self):
        from kit.agent import Request, Session
        from kit.db import connect
        from kit.training.confidence import ratings, advice
        with connect() as db:
            s = Session(db, Request(focus="english"))
            s.advance(db)
            s.confidence = "自信あり"
            s.finish(db, "???")
            self.assertEqual(ratings(db)[s.attempt], "自信あり")
            self.assertIn("予想", advice(s.confidence, False))

    def test_clock(self):
        from kit.training.clock import display
        self.assertEqual(display(60.1), "残り 01:01")
        self.assertEqual(display(-3), "時間超過 +00:03")

    def test_exam(self):
        from kit.db import connect
        from kit.training.codeexam import CodeExam
        with connect() as db:
            s = CodeExam(db)
            q = s.advance(db)
            s.submitted = s.opened + 901
            self.assertFalse(s.finish(db, rating=True, mode="exam/code")[0])
            self.assertIsNone(s.advance(db))
            self.assertNotEqual(CodeExam(db).advance(db).id, q.id)

    def test_cause(self):
        from kit.training.mistakes import classify
        from kit.db import connect
        from kit.history import record
        with connect() as db:
            key = record(db, lookup("code1"), False)
            self.assertIn("重複", classify(db, key, "code", "境界"))
        self.assertIn("境界", self.cli("notes"))

    def test_pace(self):
        from kit.db import connect
        from kit.history import history, record
        from kit.training.metrics import pace
        with connect() as db:
            self.assertEqual(pace([]), {})
            q = lookup("gram1")
            record(db, q, True, seconds=0)
            record(db, q, True, seconds=15, mode="desktop/自己評価")
            record(db, q, True, seconds=20)
            record(db, q, True, True, seconds=12)
            record(db, q, True, seconds=q.mins*60+1)
            record(db, lookup("code1"), True, seconds=3, mode="judge")
            record(db, lookup("code1"), True, seconds=900, mode="exam/code")
            self.assertEqual(pace(history(db)), {"english": (20, 1, 3), "code": (900, 1, 1)})

    def test_recap(self):
        from datetime import timedelta
        from kit.training.wrap import recap
        from kit.db import connect
        from kit.history import history, record
        from kit.agent import Session, Request
        with connect() as db:
            s = Session(db, Request(focus="english", limit=10))
            record(db, lookup("code2"), True, mode="desktop/judge")
            q = s.advance(db)
            s.helped = True
            s.finish(db, q.answers[0])
            other = s.advance(db)
            s.finish(db, other.answers[0])
            self.assertEqual(recap(s, history(db)),
                             dict(unaided=1, assisted=1, missed=0, self_rated=0,
                                  next_review=(q, s.day+timedelta(days=1))))
