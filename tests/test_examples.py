from kit.db import connect
from kit.history import history
from kit.training.examples import cases, store
from tests.base import Case


class Examples(Case):
    def test_store(self):
        with connect() as db:
            store(db, "code1", "2", "3")
            store(db, "code1", "2", "2")
            with self.assertRaises(ValueError):
                store(db, "code1", "1", "")
        with connect() as db:
            self.assertEqual(cases(db, "code1"), [("2", "2")])
            self.assertFalse(cases(db, "code2"))
            self.assertFalse(history(db))
