import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO

from kit.cli import main, build


class CliTest(unittest.TestCase):
    def test_help(self):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(main([]), 0)
        self.assertIn("院試", out.getvalue())

    def test_unknown(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            build().parse_args(["unknown"])
