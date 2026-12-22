from unittest import TestCase

from kit.bank import bank
from kit.training.skills import skill
from kit.grading import correct


class Practice(TestCase):
    def test_mail(self):
        items = bank()
        pack = [items[f"mail{i}"] for i in range(1, 9)]
        self.assertEqual(len(set(q.prompt for q in pack)), len(pack))
        for q in pack:
            self.assertEqual(skill(q.id, q.subject), "mail")
            self.assertEqual(q.subject, "english")
            self.assertTrue(correct(q.answers[0], q.answers))
            self.assertFalse(correct("?", q.answers))
        self.assertTrue(all(q.answers[0] in ("A", "B", "C") for q in pack))
        self.assertEqual(pack[-1].answers[0], "C")
