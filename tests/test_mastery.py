from tests.base import Case


class Mastery(Case):
    def test_latest(self):
        self.cli("practice", "warm2", "warm2", answers=["are", "?", "are"])
        out = self.cli("mastery")
        self.assertIn("英語  自力 0%  0/1問", out)
        self.assertIn("線形代数  自力 未着手", out)
