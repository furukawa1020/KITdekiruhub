from datetime import date, timedelta

from kit.bank import lookup
from kit.db import connect
from kit.history import history, record
from kit.training.week import compare, Window
from tests.base import Case


class Weeks(Case):
    def test_bounds_and_first(self):
        end = date(2030, 1, 3)
        with connect() as db:
            for key, offset in [("gram1", 14), ("gram1", 13), ("gram2", 7), ("gram2", 6),
                                ("gram3", 0), ("gram4", 0), ("gram5", -1)]:
                record(db, lookup(key), True, key == "gram4", 50, day=end-timedelta(days=offset))
            record(db, lookup("talk1"), True, mode="desktop/自己評価", day=end)
            current, before = compare(history(db), end)
            self.assertEqual(current["english"], Window(2, 150, 3, 2, 1))
            self.assertEqual(before["english"], Window(2, 100, 2, 1, 1))
            self.assertEqual(current["code"], Window())
