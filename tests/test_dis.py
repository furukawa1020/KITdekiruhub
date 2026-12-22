from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_dis(self):
        items = [q for q in bank().values() if q.id.startswith("dis")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "logic")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertEqual(int(by_id["dis4"].answers[0]), 2**3-2)
        self.assertEqual(int(by_id["dis7"].answers[0]), 2**6)
