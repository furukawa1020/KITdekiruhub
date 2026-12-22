from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_algo(self):
        items = [q for q in bank().values() if q.id.startswith("algo")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "algo")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertTrue(correct("O(logn)", by_id["algo1"].answers))
        self.assertEqual(int(by_id["algo4"].answers[0]), min(3+4, 1+8, 1+1+4))
