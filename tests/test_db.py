from pathlib import Path
from kit.db import connect, home
from tests.base import Case


class Storage(Case):
    def test_rollback(self):
        self.assertEqual(home(), Path(self.folder))
        with connect() as db:
            db.execute("CREATE TABLE log(n)")
            db.execute("INSERT INTO log VALUES(1)")
        with self.assertRaises(ValueError), connect() as db:
            db.execute("INSERT INTO log VALUES(2)")
            raise ValueError()
        with connect() as db:
            self.assertEqual(db.execute("SELECT SUM(n) FROM log").fetchone()[0], 1)
