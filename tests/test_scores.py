from tests.base import Case


class Scores(Case):
    def test_scales(self):
        self.cli("scores", "A", "61", "--goal", "80", "--date", "2027-01-04")
        self.cli("scores", "B", "5")
        out = self.cli("scores", "A", "52", "--date", "2026-01-03")
        self.assertIn("前回比 +9", out)
        self.assertIn("目標まで 19", out)
        self.cli("scores", "A", "nan", code=1)
