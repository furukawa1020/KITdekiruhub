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

    def test_diff(self):
        from kit.commands.judge import mismatch
        self.assertEqual(mismatch("a\nbb", "a\nbc"), "2行目 2文字目")
        self.assertIn("不足", mismatch("1\n2", "1"))
        self.assertIn("余分", mismatch("a", "a\nb"))

    def test_drafts(self):
        from kit.training import drafts
        self.assertEqual(drafts.available(), [])
        drafts.write("code1", "print('hi')")
        drafts.write("private", "other notes")
        self.assertEqual([q.id for q in drafts.available()], ["code1"])
