from tests.base import Case


class Oral(Case):
    def test_followup(self):
        self.cli("research", "metric", answers=["損失額"])
        out = self.cli("oral", "--risk", "--count", "1", answers=["", "2", ""])
        self.assertIn("損失額", out)
        self.assertIn("追加質問 ｜ 低頻度", out)
        out = self.cli("oral", "--count", "1", answers=["", "1", ""])
        self.assertIn("言い直し", out)

    def test_resilience_round(self):
        from kit.agent import Session, interpret
        from kit.db import connect
        with connect() as db:
            s = Session(db, interpret("リスクの面接を30分"))
            ids = []
            while q := s.advance(db):
                ids.append(q.id)
                s.finish(db, rating=True, mode="desktop/自己評価")
        self.assertEqual(ids, ["oral5", "oral6", "oral9", "oral10", "oral11", "oral12", "oral13", "oral14"])
