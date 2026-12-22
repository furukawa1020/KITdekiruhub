from unittest import TestCase

from kit.bank import bank
from kit.training.skills import skill
from kit.grading import correct


class Practice(TestCase):
    def test_make(self):
        items = bank()
        pack = [items[f"make{i}"] for i in range(1, 9)]
        self.assertEqual(len(set(q.prompt for q in pack)), len(pack))
        for q in pack:
            self.assertEqual(skill(q.id, q.subject), "make")
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("?", q.answers))
        self.assertTrue(correct("Could I", pack[1].answers))
        self.assertTrue(correct("owing to", pack[-1].answers))
