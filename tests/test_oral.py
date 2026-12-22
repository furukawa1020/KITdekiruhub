from tests.base import Case


class Oral(Case):
    def test_followup(self):
        self.cli("research", "metric", answers=["損失額"])
        out = self.cli("oral", "--risk", "--count", "1", answers=["", "2", ""])
        self.assertIn("損失額", out)
        self.assertIn("追加質問 ｜ 低頻度", out)
        out = self.cli("oral", "--count", "1", answers=["", "1", ""])
        self.assertIn("言い直し", out)
