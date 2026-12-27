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

    def test_strict(self):
        from kit.training.proof import verdict
        q = lookup("gram1")
        with connect() as db:
            for ok, hint, seconds, confidence, expected in [
                    (0, 0, 2, "", "誤答"), (1, 1, 14, "", "支援あり"),
                    (1, 0, 20, "勘", "勘で正解"), (1, 0, 0, "", "時間不明"),
                    (1, 0, 60, "", "通過"), (1, 0, 61, "", "時間超過")]:
                record(db, q, ok, hint, seconds)
                self.assertEqual(verdict(q, history(db)[-1], confidence), expected)

    def test_first_report(self):
        from kit.training.proof import observations, totals
        with connect() as db:
            for i in range(1, 4):
                q = lookup(f"gram{i}")
                if i == 1:
                    record(db, q, False)
                opened(db, q, self.today)
                if i == 2:
                    opened(db, q, self.today)
                record(db, q, True, seconds=11)
                record(db, q, False)
            self.assertEqual(totals(observations(db), "english"), {"初回未提出": 1, "通過": 1})

    def test_pick_next_day(self):
        from kit.training.blind import pick
        from kit.training.skills import skill
        with connect() as db:
            q = lookup("hash1")
            opened(db, q, self.today)
            record(db, q, False, mode="desktop/failed", day=self.today)
            self.assertIsNone(pick(db, "code", minutes=1))
            chosen = pick(db, "code", day=self.today+timedelta(days=1))
            self.assertNotEqual(chosen.id, q.id)
            self.assertEqual(skill(chosen.id, "code"), "hash")
            for item in bank().values():
                if item.subject == "code":
                    opened(db, item, self.today)
            self.assertIsNone(pick(db, "code"))

    def test_later_only(self):
        from kit.training.proof import later_results
        results = [(str(self.today+timedelta(days=i)), lookup(key), result) for i, key, result in [
            (0, "gram1", "勘で正解"), (0, "gram2", "通過"), (1, "gram3", "初回未提出"),
            (1, "gram4", "通過"), (2, "gram5", "通過")]]
        self.assertEqual(later_results(results, "english"), [("gram1", "gram4", True)])
        self.assertFalse(later_results(results, "code"))
