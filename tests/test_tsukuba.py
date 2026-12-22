from unittest.mock import patch
from tests.base import Case


class Tsukuba(Case):
    def test_round(self):
        with patch("kit.commands.tsukuba.monotonic", side_effect=[0, 900, 905, 1030]):
            out = self.cli("tsukuba", answers=["", "", "", "1", "1", "0", "0"])
        self.assertIn("準備 900秒 / 900秒 制限内", out)
        self.assertIn("口述 125秒 / 120秒 超過", out)
        self.assertEqual(self.cli("history").count("tsukuba"), 4)
