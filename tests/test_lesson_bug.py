from unittest import TestCase

from kit.bank import bank
from kit.training.skills import skill
from kit.grading import correct


class Practice(TestCase):
    def test_bug(self):
        items = bank()
        pack = [items[f"bug{i}"] for i in range(1, 9)]
        self.assertEqual(len(set(q.prompt for q in pack)), len(pack))
        for q in pack:
            self.assertEqual(skill(q.id, q.subject), "debug")
            self.assertEqual(q.subject, "trace")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("?", q.answers))
        self.assertEqual(pack[2].answers[0], str([1, 2].sort()))
        self.assertEqual(int(pack[6].answers[0]), [2, 5, 7].pop())
