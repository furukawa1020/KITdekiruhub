from tests.base import Case


class Diagnose(Case):
    def test_priority(self):
        self.cli("profile", "risk")
        self.cli("diagnose", "--count", "2", answers=[":a", ":a"])
        out = self.cli("diagnose", "--count", "1", answers=[":a"])
        self.assertIn("次の復習候補 リスク評価", out)
        self.assertEqual(self.cli("history").count("diagnose"), 3)
