from datetime import datetime, timedelta

from kit.bank import lookup
from kit.commands.budget import set_time
from kit.db import connect
from kit.history import record
from kit.reminders import alarm_calendar, claim, configure, snooze
from tests.base import Case


class Reminder(Case):
    now = datetime(2030, 1, 7, 20)

    def test_once_and_snooze(self):
        with connect() as db:
            self.assertFalse(claim(db, self.now))
            configure(db, True, "20:00")
            self.assertFalse(claim(db, self.now - timedelta(seconds=1)))
            self.assertTrue(claim(db, self.now))
            self.assertFalse(claim(db, self.now))
            snooze(db, self.now)
            self.assertFalse(claim(db, self.now + timedelta(minutes=9)))
            self.assertTrue(claim(db, self.now + timedelta(minutes=10)))
            self.assertFalse(claim(db, self.now + timedelta(minutes=11)))
            self.assertTrue(claim(db, self.now + timedelta(days=1)))
            configure(db, False, "20:00")
            self.assertFalse(claim(db, self.now + timedelta(days=2)))

    def test_rest_and_study(self):
        with connect() as db:
            configure(db, True, "20:00")
            set_time(db, 0)
            self.assertFalse(claim(db, self.now))
            set_time(db, 20)
            record(db, lookup("warm2"), True, day=self.now.date())
            self.assertFalse(claim(db, self.now))
            self.assertFalse(claim(db, self.now+timedelta(days=1, hours=3)))
            with self.assertRaises(ValueError):
                configure(db, True, "not a time")

    def test_calendar(self):
        with connect() as db:
            set_time(db, 0, "土日")
            data = alarm_calendar(db, "20:00", self.now)
        self.assertIn("BYDAY=MO,TU,WE,TH,FR\r\n", data)
        self.assertIn("DTSTART:20300108T200000", data)
        self.assertIn("BEGIN:VALARM", data)

    def test_targeted(self):
        from kit.reminders import suggestion, targeted
        from kit.training.preferences import Plan, save_plan
        with connect() as db:
            configure(db, True, "20:00")
            self.assertFalse(targeted(db))
            targeted(db, True)
            day = self.now.date()
            record(db, lookup("gram1"), False, day=day-timedelta(days=1))
            self.assertEqual(suggestion(db, day)[0].id, "gram1")
            record(db, lookup("code1"), False, day=day, mode="desktop/failed")
            save_plan(db, Plan(15, 100))
            self.assertFalse(claim(db, self.now))
            save_plan(db, Plan(15, 60))
            self.assertTrue(claim(db, self.now))
            snooze(db, self.now)
            record(db, lookup("gram1"), True, day=day)
            self.assertIsNone(suggestion(db, day))
            self.assertFalse(claim(db, self.now+timedelta(minutes=10)))
