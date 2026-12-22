import unittest
from kit.editor import evaluate
from kit.training.debug import advice


class Runner(unittest.TestCase):
    def test_causes(self):
        self.assertIn("添字", evaluate("code1", "print([][0])"))
        self.assertIn("手で追い", evaluate("code1", "print(0)"))
        self.assertIn("ループ", advice("時間超過"))

    def test_sample_only(self):
        self.assertIsNone(evaluate("code1", "print(6)", True))
        self.assertIn("不一致", evaluate("code1", "print(6)"))
