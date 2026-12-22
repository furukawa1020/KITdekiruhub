from tests.base import Case


class Reflection(Case):
    def test_speaking(self):
        out = self.cli("practice", "talk1", "talk4", answers=["?", "", "2", "", "0"])
        self.assertIn("解答例", out)
        self.assertEqual(self.cli("history").count("自己評価"), 2)
        self.assertIn("要復習", self.cli("history"))
