from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_stat(self):
        items = [q for q in bank().values() if q.id.startswith("stat")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "prob")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertTrue(correct("0.375", by_id["stat1"].answers))
        self.assertTrue(correct("2/4", by_id["stat7"].answers))
        self.assertTrue(correct("0.5", by_id["stat8"].answers))
