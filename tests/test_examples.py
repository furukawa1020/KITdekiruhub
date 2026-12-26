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

    def test_replay(self):
        from kit.training.examples import replay
        with connect() as db:
            store(db, "code1", "2", "2")
            store(db, "code1", "3", "0")
            msg = replay("print(input())", cases(db, "code1"))
            self.assertIn("1 / 2", msg)
            self.assertIn("反例 2", msg)
            self.assertFalse(history(db))
