from datetime import date
from tests.base import Case


class Week(Case):
    def test_readonly(self):
        self.cli("budget", "0", "土日")
        self.cli("deadline", str(date.today()), "面談")
        out = self.cli("week")
        self.assertEqual(out.count("休養日"), 2)
        self.assertIn("面談", out)
        self.assertEqual(self.cli("history"), "")
