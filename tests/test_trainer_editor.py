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

    def test_own_case(self):
        from kit.editor import experiment
        self.assertIn("7", experiment("print(int(input())+int(input()))", "3\n4"))
        self.assertIn("上限", experiment("print('x'*4097)", ""))

    def test_prediction(self):
        from kit.editor import experiment
        self.assertIn("予想と一致", experiment("print(input())", "aa", "aa"))
        self.assertIn("不一致", experiment("print(input())", "a", "b"))
        self.assertIn("実行エラー", experiment("1/0", "", "1"))
