from tests.base import Case


class Practice(Case):
    def test_dialog(self):
        out = self.cli("practice", "warm2", "warm1", "warm3", answers=["?", "ARE", ":s", ":q"])
        self.assertIn("複数形", out)
        self.assertIn("ヒントあり", self.cli("history"))
        self.assertNotIn("warm1", self.cli("history"))
        self.assertIn("解答例 6", self.cli("practice", "warm1", answers=[":a"]))
