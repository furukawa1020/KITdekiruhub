from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_gram(self):
        items = [q for q in bank().values() if q.id.startswith("gram")]
        self.assertGreaterEqual(len(items), 12)
        for q in items:
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertFalse(correct("have", by_id["gram1"].answers))
        self.assertTrue(correct("DID", by_id["gram12"].answers))
