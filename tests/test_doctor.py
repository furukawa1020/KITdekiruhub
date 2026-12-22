from pathlib import Path
from tests.base import Case
from kit.cli import build


class Doctor(Case):
    def test_sanity(self):
        self.assertIn("動作確認 OK", self.cli("doctor"))
        self.cli("custom", "--init")
        self.assertIn("個人教材 1問", self.cli("doctor"))

    def test_documentation(self):
        guide = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
        for name in build()._subparsers._group_actions[0].choices:
            with self.subTest(command=name):
                self.assertIn("kit " + name, guide)
