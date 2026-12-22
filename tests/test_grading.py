from unittest import TestCase
from kit.grading import correct


class Grading(TestCase):
    def test_exact(self):
        for text in ("２/４", ".5", "0.500"):
            self.assertTrue(correct(text, ("1/2",)))
        for text in ("1/0", "", "0.49999", "5e99", "one"):
            self.assertFalse(correct(text, ("1/2",)))
        self.assertTrue(correct("  Are ", ("is", "are")))
