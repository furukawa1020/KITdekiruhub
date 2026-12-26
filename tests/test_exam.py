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

    def test_english_history(self):
        from kit.training.results import english_history
        with connect() as db:
            self.assertFalse(english_history(db))
            for n in [2, 3]:
                paper = Paper(db)
                for q in paper.items[:n]:
                    paper.answer(q.answers[0])
                paper.finish(db)
        with connect() as db:
            self.assertEqual([(r["score"], r["submitted"]) for r in english_history(db)],
                             [(3, 3), (2, 2)])

    def test_code_history(self):
        from kit.training.results import code_history
        from kit.training.codeexam import CodeExam
        from kit.bank import lookup
        from kit.history import record
        with connect() as db:
            record(db, lookup("code1"), True, mode="desktop/judge")
            for elapsed, passed in [(900.1, True), (70, False), (900, True)]:
                s = CodeExam(db)
                s.advance(db)
                s.submitted = s.started + elapsed
                s.finish(db, rating=passed, mode="exam/code")
            self.assertEqual([r[-1] for r in code_history(db)], ["通過", "未通過", "時間超過"])

    def test_audio_rotation(self):
        from kit.training.hub import AudioSet
        from kit.training.skills import skill
        with connect() as db:
            s = AudioSet(db)
            order = []
            while q := s.advance(db):
                order.append(skill(q.id, q.subject))
                s.finish(db, q.answers[0])
            self.assertEqual(order, ["listen", "dict"]*2)
            self.assertTrue(set(AudioSet(db).order).isdisjoint(s.order))
