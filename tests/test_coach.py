from tests.base import Case


class Coach(Case):
    def test_continue(self):
        out = self.cli("coach", "--minutes", "20", answers=[":s", ":a", ":q"])
        self.assertIn("0/1問", out)
        self.assertEqual(out.count("目安"), 3)
        self.assertEqual(len(self.cli("history").splitlines()), 1)
