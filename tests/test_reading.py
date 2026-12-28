from unittest import TestCase
from kit.training.reading import ITEMS


class Reading(TestCase):
    def verify(self, topic, first, second):
        for i, solution in enumerate([first, second], 1):
            item = ITEMS[f"{topic}-{i}"]
            self.assertTrue(all(item.grade(solution[0], int(solution[1]))))
            for k, choice in enumerate("ABC"):
                self.assertTrue(item.feedback[k])
                for line in range(1, len(item.lines)+1):
                    self.assertEqual(item.grade(choice, line), (choice == solution[0], str(line) == solution[1]))
            with self.assertRaises(ValueError):
                item.grade("", 0)

    def test_visit(self):
        self.verify("visit", "B3", "C4")

    def test_deadline(self):
        self.verify("deadline", "A2", "B3")

    def test_exception(self):
        self.verify("exception", "C2", "A4")

    def test_figures(self):
        self.verify("figures", "B2", "C4")

    def test_causal(self):
        self.verify("causal", "C3", "A4")

    def test_scope(self):
        self.verify("scope", "B2", "C5")

    def test_recovery(self):
        self.verify("recovery", "A2", "B3")

    def test_alerts(self):
        self.verify("alerts", "C2", "B4")

    def test_contrast(self):
        self.verify("contrast", "B3", "A2")

    def test_revision(self):
        self.verify("revision", "C3", "A4")

    def test_equipment(self):
        self.verify("equipment", "C2", "A4")

    def test_withdraw(self):
        self.verify("withdraw", "B3", "A4")

    def test_scores(self):
        self.verify("scores", "B2", "C3")

    def test_calibrate(self):
        self.verify("calibrate", "A2", "B4")

    def test_shuttle(self):
        self.verify("shuttle", "C2", "A4")

    def test_pilot(self):
        self.verify("pilot", "B2", "C4")

    def test_stock(self):
        self.verify("stock", "C2", "A5")

    def test_migration(self):
        self.verify("migration", "B2", "C4")

    def test_seminar(self):
        self.verify("seminar", "A3", "B4")

    def test_response(self):
        self.verify("response", "B1", "A4")


from tests.base import Case


class ReadingHistory(Case):
    def test_incorrect_reason(self):
        from kit.training.readlog import ordered, save
        from kit.db import connect
        from datetime import date, timedelta
        day = date.today()
        with connect() as db:
            save(db, "scope-2", (True, False), day)
            self.assertNotEqual(ordered(db, day)[0], "scope-2")
            tomorrow = day+timedelta(days=1)
            self.assertEqual(ordered(db, tomorrow)[0], "scope-2")
            save(db, "scope-2", (True, True), tomorrow)
            self.assertNotEqual(ordered(db, tomorrow+timedelta(days=1))[0], "scope-2")

    def test_latest_only(self):
        from kit.training.readlog import breakdown, save
        from kit.db import connect
        with connect() as db:
            save(db, "alerts-1", (False, False))
            save(db, "alerts-1", (True, True))
            save(db, "recovery-2", (True, False))
            counts, retry = breakdown(db)
            self.assertEqual(retry, ["recovery-2"])
            self.assertEqual(counts, {(True, True): 1, (True, False): 1})
