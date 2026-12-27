from datetime import date, timedelta
from kit.db import connect
from kit.bank import lookup, bank
from kit.history import history, record
from kit.training.exposure import opened, displays
from tests.base import Case


class Proof(Case):
    today = date(2030, 5, 9)

    def test_first_view(self):
        with connect() as db:
            q = lookup("gram1")
            opened(db, q, self.today)
            n = record(db, q, True)
            opened(db, q, self.today)
            record(db, q, False)
            self.assertEqual(displays(db)[q.id]["first_attempt"], n)
            q = lookup("gram2")
            opened(db, q, self.today)
            opened(db, q, self.today)
            record(db, q, True)
            self.assertIsNone(displays(db)[q.id]["first_attempt"])
            self.assertEqual(displays(db)[q.id]["views"], 2)

    def test_unsubmitted(self):
        from kit.training.codeexam import CodeExam
        from kit.training.mini import Paper
        with connect() as db:
            first = CodeExam(db).advance(db)
            eng = Paper(db).items[0]
            for q in [first, eng]:
                opened(db, q, self.today)
            self.assertNotEqual(first, CodeExam(db).advance(db))
            self.assertNotIn(eng, Paper(db).items)
            self.assertFalse(history(db))
