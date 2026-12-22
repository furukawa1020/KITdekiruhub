from kit.bank import bank, lookup
from kit.training.listening import transcript
from tests.base import Case


class Audio(Case):
    def test_transcripts(self):
        items = [q for q in bank().values() if q.id.startswith("listen")]
        self.assertEqual(len(items), 10)
        self.assertIsNone(transcript(lookup("gram1")))
        for q in items:
            self.assertIn(q.answers[0], ["A", "B", "C"])
            self.assertNotIn(transcript(q), q.prompt)
            self.assertGreater(len(transcript(q).split()), 7)
