from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_calc(self):
        items = [q for q in bank().values() if q.id.startswith("calc")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "analysis")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertEqual(int(by_id["calc5"].answers[0]), 2**2 + 6)
        self.assertTrue(correct("0.5", by_id["calc7"].answers))
