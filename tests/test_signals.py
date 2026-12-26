from datetime import date, timedelta
from kit.db import connect
from kit.bank import lookup
from kit.history import history, record
from kit.training.confidence import save
from kit.training import priority
from tests.base import Case


class Signals(Case):
    day = date(2030, 4, 1)

    def put(self, db, ok, key="gram1", rating="", days=1, seconds=10, mode="desktop"):
        attempt = record(db, lookup(key), ok, seconds=seconds, mode=mode,
                         day=self.day-timedelta(days=days))
        save(db, attempt, rating)

    def test_recent(self):
        with connect() as db:
            for ok in [0, 0, 1, 1, 1, 1]:
                self.put(db, ok)
            self.put(db, True, mode="desktop/自己評価")
            self.assertEqual(priority.recent(history(db)), {"grammar": (4, 5)})

    def test_flags(self):
        from kit.training.confidence import ratings
        with connect() as db:
            self.put(db, False, rating="自信あり")
            self.put(db, True, "gram2", "勘")
            self.assertEqual(priority.confidence_flags(history(db), ratings(db)),
                             {"gram1": "自信のあった誤答", "gram2": "勘で正解"})
            self.put(db, True, days=0)
            self.assertNotIn("gram1", priority.confidence_flags(history(db), ratings(db)))

    def test_limit(self):
        from kit.bank import bank
        with connect() as db:
            self.put(db, True, seconds=61)
            self.put(db, True, "code1", seconds=400, mode="judge")
            self.assertEqual(priority.over_time(history(db), bank()), {"gram1"})
            self.put(db, True, seconds=60)
            self.assertFalse(priority.over_time(history(db), bank()))
