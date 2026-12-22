from datetime import date
from kit.commands.review import schedule
from kit.db import connect
from kit.history import history, record
from kit.bank import lookup
from tests.base import Case


class Review(Case):
    def test_intervals(self):
        with connect() as db:
            for i, (ok, hint, expected) in enumerate([(0, 0, 2), (1, 0, 4), (1, 0, 8), (1, 1, 5)]):
                record(db, lookup("warm1"), ok, hint, day=date(2025, 2, 1+i))
                self.assertEqual(schedule(history(db))["warm1"], date(2025, 2, expected))
