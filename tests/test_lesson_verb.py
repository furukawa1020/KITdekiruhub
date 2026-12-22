from unittest import TestCase

from kit.bank import bank
from kit.training.skills import skill
from kit.grading import correct


class Practice(TestCase):
    def test_verb(self):
        items = bank()
        pack = [items[f"verb{i}"] for i in range(1, 11)]
        self.assertEqual(len(set(q.prompt for q in pack)), len(pack))
        for q in pack:
            self.assertEqual(skill(q.id, q.subject), "verb")
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("?", q.answers))
        self.assertTrue(correct("HAS OPERATED", pack[4].answers))
        self.assertFalse(correct("was", pack[6].answers))
