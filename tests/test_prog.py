from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_prog(self):
        items = [q for q in bank().values() if q.id.startswith("prog")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "trace")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertEqual(int(by_id["prog1"].answers[0]), sum(range(2, 7, 2)))
        self.assertEqual(by_id["prog3"].answers[0], "graduate"[1:6:2])
        self.assertEqual(int(by_id["prog5"].answers[0]), sum(i for i in range(1, 6) if i%2))
