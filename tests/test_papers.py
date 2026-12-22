from tests.base import Case


class Papers(Case):
    def test_latest(self):
        self.cli("papers", "A", "2024", "Q1", "4", "5")
        self.cli("papers", "A", "2025", "Q1", "1", "5")
        out = self.cli("papers", "A", "2024", "Q1", "5", "5")
        self.assertIn("6/10", out)
        self.assertEqual(out.count("再挑戦"), 1)
        self.assertNotIn("Q1", self.cli("papers", "B"))
        self.cli("papers", "A", "2026", "Q1", "6", "5", code=1)
