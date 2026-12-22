from tests.base import Case


class Notes(Case):
    def test_fix(self):
        self.cli("practice", "warm1", answers=["0"])
        out = self.cli("notes", "1", "計算", answers=["積を確認"])
        self.assertIn("積を確認", out)
        self.cli("practice", "warm1", answers=["6"])
        self.assertNotIn("practice warm1", self.cli("notes"))
        self.assertIn("計算 1件", self.cli("notes", "--all"))
