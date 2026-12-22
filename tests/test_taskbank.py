import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from kit.bank import bank
from kit.commands.codebook import CASES
from kit.commands.judge import check


def check_reference(case, key, program):
    with TemporaryDirectory() as temp:
        path = Path(temp) / "reference.py"
        path.write_text(program, encoding="utf-8")
        for data, expected in CASES[key]:
            with case.subTest(task=key, stdin=data):
                case.assertIsNone(check(path, data, expected))


class Coverage(unittest.TestCase):
    def test_exact(self):
        path = Path(__file__).resolve().parents[1] / "kit" / "data"
        tasks = {q.id: q for q in bank(path.glob("*.txt")).values() if q.subject == "code"}
        self.assertEqual(set(tasks), set(CASES))
        for q in tasks.values():
            self.assertEqual(q.answers[0], "@self")
            self.assertTrue(q.answers[1])
            self.assertGreaterEqual(len(CASES[q.id]), 4)

    def test_generated(self):
        from kit.commands.codebook import EXAMPLES
        from kit.training.oracle import expand
        self.assertEqual(expand(EXAMPLES), CASES)
        self.assertNotEqual(expand(EXAMPLES, seed=99), CASES)
        for key, values in CASES.items():
            self.assertEqual(len(values), len(EXAMPLES[key])+4)
            self.assertEqual(values[0], EXAMPLES[key][0])
