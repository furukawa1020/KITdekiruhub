from unittest import TestCase
from kit.commands.codebook import CASES
from kit.training.stress import extra


class Stress(TestCase):
    def test_all_tasks(self):
        for key in CASES:
            seed, batch = extra(key, 333)
            self.assertEqual(extra(key, seed)[1], batch)
            self.assertEqual(len(dict(batch)), 5)
            self.assertTrue(set(dict(batch)).isdisjoint(dict(CASES[key])))
        with self.assertRaises(ValueError):
            extra("code1", 1, 0)

    def test_run(self):
        from kit.training.stress import run
        good = "print(sum(x for x in map(int,input().split()) if x%2 == 0))"
        self.assertIsNone(run("code1", good, 7)[1])
        message, pair = run("code1", "print(999)", 7)
        self.assertIn("番号 7", message)
        self.assertEqual(pair, extra("code1", 7)[1][0])

    def test_answer_table_is_insufficient(self):
        from kit.editor import evaluate
        program = f"print({dict(CASES['code1'])!r}.get(input(), 'wrong'))"
        self.assertIsNone(evaluate("code1", program))
        self.assertIn("追試", evaluate("code1", program, blind=True))
        self.assertIsNone(evaluate("code1", program, sample=True, blind=True))
