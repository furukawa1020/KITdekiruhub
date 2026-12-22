from tests.base import Case


class Focus(Case):
    def test_limit(self):
        self.cli("budget", "40")
        out = self.cli("today", "--quick", "--focus", "linear")
        self.assertIn("線形代数", out)
        self.assertNotIn("英語", out)
        self.assertIn("40分", self.cli("budget"))
        out = self.cli("coach", "--quick", "--focus", "code", answers=[":a"])
        self.assertIn("0/1問", out)
        self.cli("coach", "--minutes", "-1", code=1)
