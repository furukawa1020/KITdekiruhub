from tests.base import Case
from kit.db import connect
from kit.history import history
from kit.training.mini import Paper


class MiniTests(Case):
    def test_delay(self):
        with connect() as db:
            paper = Paper(db)
            for q in paper.items:
                self.assertTrue(paper.answer(q.answers[0]))
            self.assertEqual(history(db), [])
            self.assertEqual(paper.finish(db), 8)
            self.assertEqual(len(history(db)), 8)
            with self.assertRaises(ValueError):
                paper.finish(db)
            self.assertFalse(set(paper.items) & set(Paper(db).items))

    def test_timeout(self):
        t = [0]
        with connect() as db:
            paper = Paper(db, now=lambda: t[0])
            self.assertTrue(paper.answer(""))
            t[0] = 480
            self.assertFalse(paper.answer("late"))
            self.assertEqual(paper.finish(db), 0)
            self.assertEqual(len(history(db)), 1)
