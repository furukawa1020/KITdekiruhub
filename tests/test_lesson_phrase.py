from unittest import TestCase

from kit.bank import bank
from kit.training.skills import skill
from kit.grading import correct


class Practice(TestCase):
    def test_phrase(self):
        items = bank()
        pack = [items[f"phrase{i}"] for i in range(1, 11)]
        self.assertEqual(len(set(q.prompt for q in pack)), len(pack))
        for q in pack:
            self.assertEqual(skill(q.id, q.subject), "phrase")
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("?", q.answers))
        self.assertTrue(correct("fill out", pack[4].answers))
        self.assertFalse(correct("fill", pack[4].answers))
