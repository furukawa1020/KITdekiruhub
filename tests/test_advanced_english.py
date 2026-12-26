from unittest import TestCase

from kit.bank import bank
from kit.grading import grade
from kit.training.skills import skill
from kit.training.hub import ENGLISH


class Advanced(TestCase):
    def check_group(self, prefix, group, answers):
        items = bank()
        self.assertIn(group, ENGLISH)
        for n, answer in enumerate(answers, 1):
            q = items[prefix + str(n)]
            self.assertEqual(skill(q.id, q.subject), group)
            if answer == "@self":
                self.assertEqual(q.answers[0], answer)
                self.assertTrue(q.answers[1])
            else:
                self.assertTrue(grade(q, answer))
                self.assertFalse(grade(q, "???"))
                if answer in ("A", "B", "C"):
                    self.assertIn(answer+" ", q.prompt)

    def test_abstract(self):
        self.check_group("abstract", "abstract", ['B', 'A', 'C', 'B', 'A', 'C', 'A', 'B'])

    def test_scope(self):
        self.check_group("scope", "scope", ['B', 'A', 'C', 'B', 'A', 'C', 'B', '18'])

    def test_compare(self):
        self.check_group("compare", "compare", ['75', '8', '90', '60', '15', '100', '120', '100'])

    def test_condition(self):
        self.check_group("condition", "condition", ['A', 'B', '4', 'C', 'A', 'B', 'B', '1'])

    def test_refer(self):
        self.check_group("refer", "refer", ['A', 'B', 'plan', 'B', 'A', 'C', 'A', 'B'])

    def test_action(self):
        self.check_group("action", "action", ['B', 'A', 'C', 'A', 'B', 'C', '10:15', 'B'])

    def test_changed(self):
        self.check_group("changed", "listen", ['B', 'A', 'C', 'B', 'A', 'C', 'B', 'C'])

    def test_dictneg(self):
        self.check_group("dictneg", "dict", ["I don't need a receipt.", "She can't attend the meeting.", "We haven't received your payment yet.", "The door isn't locked.", "They didn't mention the delay.", "The results weren't available yesterday.", "It won't take more than an hour.", "You shouldn't share the raw data."])

    def test_prepverb(self):
        self.check_group("prepverb", "prepverb", ['on', 'to', 'from', 'of', 'from', 'to', 'for', 'on'])

    def test_researchtalk(self):
        self.check_group("researchtalk", "talk", ['@self', '@self', '@self', '@self', '@self', '@self', '@self', '@self'])
