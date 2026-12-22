from tests.base import Case


class Drafts(Case):
    def test_separate(self):
        out = self.cli("research", "why", answers=["課題A"])
        self.assertIn("次は gap", out)
        self.assertIn("課題A", self.cli("research"))
        self.assertNotIn("課題A", self.cli("research", "--name", "別案"))
        self.assertNotIn("課題A", self.cli("research", "why", answers=["課題B"]))
