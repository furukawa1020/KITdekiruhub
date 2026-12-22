from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_sys(self):
        items = [q for q in bank().values() if q.id.startswith("sys")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "systems")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertEqual(2**int(by_id["sys4"].answers[0]), 4096)
        self.assertTrue(correct("5/2", by_id["sys8"].answers))
