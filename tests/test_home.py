from datetime import date
from unittest.mock import patch
from tests.base import Case


class Landing(Case):
    @patch("sys.stdin.isatty", return_value=False)
    def test_noninteractive(self, tty):
        self.assertIn("最初は", self.cli())
        self.cli("profile", "risk")
        self.cli("deadline", str(date.today()), "締切テスト")
        out = self.cli()
        self.assertNotIn("最初は", out)
        self.assertIn("締切テスト", out)
        self.assertIn("次の1問", out)

    @patch("sys.stdin.isatty", return_value=True)
    def test_menu(self, tty):
        self.assertIn("演習回数の変化", self.cli(answers=["6"]))
