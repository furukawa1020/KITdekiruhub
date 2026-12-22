from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_risk(self):
        items = [q for q in bank().values() if q.id.startswith("risk")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "risk")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertTrue(correct("9/108", by_id["risk8"].answers))
        self.assertTrue(correct("298/10000", by_id["risk7"].answers))
