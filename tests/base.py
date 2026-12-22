import os
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from kit.cli import main


class Case(unittest.TestCase):
    def setUp(self):
        self.folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, KIT_HOME=self.folder))

    def cli(self, *args, answers=(), code=0):
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out), patch("builtins.input", side_effect=answers):
            self.assertEqual(main(list(args)), code, out.getvalue())
        return out.getvalue()
