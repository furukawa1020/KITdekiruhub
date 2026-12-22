from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_la(self):
        items = [q for q in bank().values() if q.id.startswith("la")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "linear")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertEqual(int(by_id["la1"].answers[0]), 1*5-2*3)
        self.assertTrue(correct("3.50", by_id["la6"].answers))
        self.assertEqual(int(by_id["la8"].answers[0]), 4*2**3)
