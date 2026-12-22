from kit.db import connect
from kit.history import history, record
from kit.bank import lookup
from tests.base import Case


class History(Case):
    def test_save(self):
        with connect() as db:
            record(db, lookup("warm2"), False)
            record(db, lookup("warm1"), True, True, 18.9)
            self.assertNotIn("answer", history(db)[0].keys())
        out = self.cli("history", "--limit", "1")
        self.assertIn("18秒", out)
        self.assertNotIn("warm2", out)
