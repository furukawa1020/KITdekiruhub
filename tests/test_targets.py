from datetime import date, timedelta
from tests.base import Case


class Targets(Case):
    def test_date(self):
        self.cli("target", "A", str(date.today() + timedelta(days=3)))
        self.assertIn("あと3日", self.cli("target", "B"))
        self.cli("target", "A", "2029-02-29", code=1)
        self.assertIn("日程未定", self.cli("target"))
