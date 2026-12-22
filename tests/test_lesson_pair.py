from unittest import TestCase

from kit.bank import bank
from kit.training.skills import skill
from kit.grading import correct


class Practice(TestCase):
    def test_pair(self):
        items = bank()
        pack = [items[f"pair{i}"] for i in range(1, 7)]
        self.assertEqual(len(set(q.prompt for q in pack)), len(pack))
        for q in pack:
            self.assertEqual(skill(q.id, q.subject), "pair")
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("?", q.answers))
        self.assertEqual(set(q.answers[0] for q in pack), set("ABC"))
        self.assertTrue(all("\n" in q.prompt for q in pack))
