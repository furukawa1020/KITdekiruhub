from datetime import date, timedelta

from kit.db import connect
from kit.exam import parse, question
from kit.exam.pilot import Goal, plan
from kit.history import history, record
from tests.base import Case


class Pilot(Case):
    day = date.today()
    yesterday = day - timedelta(days=1)

    def setUp(self):
        super().setUp()
        self.db = self.enterContext(connect())

    def picks(self, **kw):
        return plan(self.db, self.day, Goal(**kw))

    def test_decision(self):
        pick = self.picks()[0]
        self.assertTrue(pick.reason)
        self.assertTrue(pick.topic.minutes)
        self.assertFalse(history(self.db))
        record(self.db, question(pick.qid), True, day=self.day)
        self.assertNotEqual(self.picks()[0].qid, pick.qid)

    def test_rest(self):
        from kit.commands.budget import set_time
        set_time(self.db, 0)
        self.assertFalse(self.picks())
        set_time(self.db, 5)
        record(self.db, question("v-x-calls-1"), True, seconds=180, day=self.day)
        self.assertFalse(self.picks())
