from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_vocab(self):
        items = [q for q in bank().values() if q.id.startswith("vocab")]
        self.assertGreaterEqual(len(items), 18)
        for q in items:
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertTrue(correct("SUMMARISE", by_id["vocab13"].answers))
        self.assertEqual(len(by_id["vocab18"].answers[0]), 12)
