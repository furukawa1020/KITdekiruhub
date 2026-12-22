from tests.base import Case


class Written(Case):
    def test_atomic_quit(self):
        self.cli("written", answers=["1", ":q"])
        self.assertFalse(self.cli("history"))
        out = self.cli("written", answers=["", "", ""])
        self.assertIn("得点 0/3", out)
        self.assertEqual(self.cli("history").count("written"), 3)
