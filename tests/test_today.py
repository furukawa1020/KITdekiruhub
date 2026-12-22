from datetime import date
from kit.db import connect
from kit.commands.today import plan
from kit.commands.budget import set_time
from kit.history import record
from kit.bank import lookup
from tests.base import Case


class Plan(Case):
    def test_short_review(self):
        with connect() as db:
            record(db, lookup("warm1"), False, day=date(2026, 2, 2))
            day = date(2026, 2, 3)
            set_time(db, 0)
            self.assertFalse(plan(db, day))
            items = plan(db, day, 5)
            self.assertEqual(items[0][0].id, "warm1")
            self.assertLessEqual(sum(q.mins for q, _ in items), 5)
            self.assertEqual(len(items), len({q.id for q, _ in items}))
