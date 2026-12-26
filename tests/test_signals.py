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

    def test_queue(self):
        from kit.bank import bank
        with connect() as db:
            self.put(db, True, "gram1", seconds=101)
            self.put(db, True, "gram2", "勘")
            self.put(db, False, "gram3")
            self.put(db, True, "gram3")
            self.put(db, False, "gram4", "自信あり")
            queue = lambda: priority.review_queue(db, history(db), self.day, bank())
            self.assertEqual(list(queue()), ["gram4", "gram3", "gram2", "gram1"])
            self.put(db, True, "gram4", days=0)
            self.assertNotIn("gram4", queue())

    def test_priority(self):
        from kit.training.select import daily
        with connect() as db:
            self.put(db, True, "gram2", "勘")
            self.assertIn("勘", daily(db, self.day, 10)[0][1])
            self.assertTrue(all(q.subject == "code" for q, _ in daily(db, self.day, 10, coding_share=1)))
            self.assertEqual(daily(db, self.day, 0), [])

    def test_transfer_after_recovery(self):
        from kit.training.select import daily
        with connect() as db:
            self.put(db, False)
            self.put(db, True, days=0)
            q, reason = daily(db, self.day, 15)[0]
            self.assertIn("初見類題", reason)
            self.assertNotEqual(q.id, "gram1")
            self.put(db, True, q.id, days=0)
            self.assertNotIn("初見類題", daily(db, self.day, 15)[0][1])

    def test_calibration(self):
        from kit.training.confidence import calibration
        with connect() as db:
            self.put(db, False, rating="自信あり")
            self.put(db, True, rating="勘")
            self.put(db, True)
            self.assertEqual(calibration(db, history(db)), {"自信あり": (0, 1), "勘": (1, 1)})

    def test_skill_priority(self):
        from kit.training.priority import weak_groups
        with connect() as db:
            self.put(db, False, "gram1")
            self.put(db, True, "gram2")
            self.put(db, False, "vocab1")
            self.assertEqual(weak_groups(history(db)), [("words", 0, 1), ("grammar", 1, 2)])
