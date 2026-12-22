from datetime import date, timedelta
from tests.base import Case
from kit.agent import interpret, Session, overview
from kit.db import connect


class Agent(Case):
    def test_japanese(self):
        self.assertEqual(interpret("疲れた").limit, 5)
        self.assertEqual(interpret("英語を１０分だけ").limit, 10)
        self.assertTrue(interpret("リスクの面接").risk_interview)
        for text in ("xyz", "0分"):
            with self.assertRaises(ValueError):
                interpret(text)

    def test_review(self):
        day = date(2030, 5, 1)
        with connect() as db:
            s = Session(db, interpret("リスクの面接を1問"), day)
            q = s.advance(db)
            self.assertEqual(q.id, "oral5")
            s.helped = True
            ok, tomorrow = s.finish(db, rating=True)
            self.assertTrue(ok)
            self.assertEqual(s.passed, 0)
            self.assertIsNone(s.advance(db))
            self.assertEqual(tomorrow, day + timedelta(days=1))
            self.assertEqual(overview(db, tomorrow)["reviews"], 1)
            self.assertEqual(Session(db, interpret("復習"), tomorrow).advance(db), q)

    def test_adapt(self):
        with connect() as db:
            s = Session(db, interpret("英語を10分"))
            q = s.advance(db)
            self.assertEqual(q.subject, "english")
            with self.assertRaises(ValueError):
                s.finish(db, "  ")
            self.assertTrue(s.finish(db, q.answers[0])[0])
            self.assertNotEqual(s.advance(db), q)
            self.assertIn(Session(db, interpret("数学")).advance(db).subject,
                          ("linear", "analysis", "prob"))
