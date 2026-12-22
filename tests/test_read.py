from unittest import TestCase

from kit.bank import bank
from kit.grading import correct


class Exercises(TestCase):
    def test_read(self):
        items = [q for q in bank().values() if q.id.startswith("read")]
        self.assertGreaterEqual(len(items), 8)
        for q in items:
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("???", q.answers))
        by_id = bank()
        self.assertTrue(all(q.answers[0] in "ABC" for q in items))
        self.assertFalse(correct("A", by_id["read4"].answers))
