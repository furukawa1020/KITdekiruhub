from tests.base import Case


class Tasks(Case):
    def test_schedule(self):
        self.cli("deadline", "2030-01-01", "出願")
        out = self.cli("deadline", "2001-01-01", "英語")
        self.assertLess(out.index("期限超過"), out.index("出願"))
        self.assertNotIn("英語", self.cli("deadline", "--done", "2"))
        self.cli("deadline", "--done", "2", code=1)
