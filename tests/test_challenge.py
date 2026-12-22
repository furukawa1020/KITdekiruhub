from pathlib import Path
from unittest.mock import patch

from tests.base import Case


class Challenge(Case):
    def test_timed(self):
        with patch("kit.commands.challenge.time", return_value=100):
            self.cli("challenge", "code2", "--minutes", "1")
        f = next(Path(self.folder).glob("solutions/*.py"))
        f.write_text("# work")
        self.cli("challenge", "code2")
        self.assertEqual(f.read_text(), "# work")
        with patch("kit.commands.challenge.judge", return_value=True):
            out = self.cli("challenge", "code2", "--submit", code=1)
        self.assertIn("時間超過", out)
        self.assertIn("要復習", self.cli("history"))
        self.cli("challenge", "code2")
        self.assertEqual(len(list(f.parent.glob("*.py"))), 2)
