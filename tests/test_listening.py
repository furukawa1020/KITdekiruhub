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

    def test_speech_paths(self):
        from unittest.mock import patch
        from kit.training.voice import speak
        with patch("kit.training.voice.backend", return_value=None):
            self.assertIn("台本", speak("test"))
        for backend in ("windows", "say", "espeak"):
            with patch("kit.training.voice.backend", return_value=backend), \
                    patch("kit.training.voice.run") as run:
                self.assertFalse(speak("it's nine", slow=True))
                self.assertEqual(run.call_args.args[1], "it's nine")
                self.assertNotIn("it's nine", str(run.call_args.args[0]))

    def test_dictation(self):
        from kit.grading import grade
        from kit.training.listening import differences
        self.assertTrue(grade(lookup("dict1"), "please check YOUR email"))
        self.assertFalse(grade(lookup("dict1"), "Please check email."))
        self.assertEqual(differences("go now", "go home now"), ["抜けた語　home"])
        self.assertEqual(differences("a cat", "the cat"), ["聞き違い　a → the"])
        self.assertEqual(differences("a blue cat", "a cat"), ["余分な語　blue"])

    def test_negative_contractions(self):
        from kit.training.listening import differences
        from kit.grading import grade
        q = lookup("dictneg1")
        self.assertTrue(grade(q, "I DON’T need a receipt"))
        self.assertFalse(grade(q, "I need a receipt."))
        self.assertEqual(differences("I need a receipt.", q.answers[0]), ["抜けた語　don't"])
