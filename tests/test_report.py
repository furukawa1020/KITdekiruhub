from datetime import date, timedelta
from kit.db import connect
from kit.history import record
from kit.bank import lookup
from tests.base import Case


class Report(Case):
    def test_boundary(self):
        self.assertIn("記録なし", self.cli("report"))
        with connect() as db:
            for n in (6, 7, 13, 14):
                record(db, lookup("warm1"), True, n == 6, day=date.today()-timedelta(days=n))
        out = self.cli("report")
        self.assertIn("変化 -1", out)
        self.assertIn("自力 0%", out)
        self.assertIn("復習候補 ｜ 線形代数", out)
