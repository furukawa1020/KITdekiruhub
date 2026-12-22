from tests.base import Case


class Budget(Case):
    def test_overrides(self):
        self.cli("budget", "0", "土日")
        self.cli("budget", "1500", code=1)
        out = self.cli("budget", "20")
        self.assertEqual(out.count("休養日"), 2)
        self.assertEqual(out.count("20分"), 5)
