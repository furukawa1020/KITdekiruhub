import os
import unittest
from kit.db import connect
from kit.exam import interview
from kit.history import history
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class InterviewUI(Window):
    def speak(self):
        self.click("回答を始める")
        self.click("回答を終える")

    def complete(self):
        self.click("説明できた")
        self.click("追加回答を終える")
        self.click("追加も説明できた")

    def test_research(self):
        self.click("模擬面接")
        self.click("研究面接")
        self.assertTrue(self.app.busy)
        self.speak()
        self.complete()
        with connect() as db:
            self.assertTrue(interview.rows(db)[0]["passed"])
            self.assertFalse(history(db))
        self.assertFalse(self.app.busy)

    def test_risk(self):
        self.assertFalse(set(interview.TRACKS["research"][1]) & set(interview.TRACKS["risk"][1]))
        self.click("模擬面接")
        self.click("リスク・レジリエンス")
        self.assertIn(interview.lookup("oral5").prompt, self.labels())
        self.speak()
        self.complete()
        with connect() as db:
            self.assertEqual(interview.rows(db)[0]["track"], "risk")

    def test_follow(self):
        view = interview.Interview(self.app, "risk")
        self.speak()
        self.click("要練習")
        self.assertTrue(any("具体例を一つ" in text for text in self.labels()))
        self.click("追加回答を終える")
        self.click("追加も説明できた")
        view.save(False)
        with connect() as db:
            self.assertEqual([(r["passed"], r["follow"]) for r in interview.rows(db)], [(0,1)])

    def test_timing(self):
        from unittest.mock import patch
        with patch("kit.exam.interview.monotonic", side_effect=[0, 12, 52, 65, 82]):
            interview.Interview(self.app, "research")
            self.speak()
            self.complete()
        self.assertIn("準備 12秒　回答 40秒　追加 17秒", self.labels())
        with connect() as db:
            r = interview.rows(db)[0]
            self.assertEqual((r["preparation"], r["speech"], r["extra"]), (12,40,17))

    def test_three(self):
        self.click("模擬面接")
        self.click("研究面接 3問")
        for _ in range(3):
            self.speak()
            self.complete()
        self.assertIn("説明できた数　主質問 3/3　追加質問 3/3", self.labels())
        with connect() as db:
            self.assertEqual(len({r["qid"] for r in interview.rows(db)}), 3)

    def test_edit(self):
        from tests.test_daily_coach import widgets
        self.click("模擬面接")
        self.click("研究計画メモ")
        self.click(interview.QUESTIONS["fit"])
        self.click("メモを保存")
        self.assertIn("メモを入力してください。", self.labels())
        field = next(w for w in widgets(self.app.body) if w.winfo_class() == "Text")
        field.insert("1.0", "接点\n評価")
        self.click("メモを保存")
        self.assertIn("接点\n評価", self.labels())
        self.assertIn("接点\n評価", self.cli("research"))

    def test_no_early_notes(self):
        self.cli("research", "fit", answers=["説明前は隠す"])
        self.cli("research", "why", answers=["無関係なメモ"])
        interview.Interview(self.app, "research", key="oral1")
        self.assertNotIn("説明前は隠す", self.labels())
        self.speak()
        self.assertIn("説明前は隠す", self.labels())
        self.assertNotIn("無関係なメモ", self.labels())

    def test_later(self):
        from datetime import date, timedelta
        interview.Interview(self.app, "research")
        self.speak()
        self.click("説明できた")
        self.click("追加回答を終える")
        self.click("追加は要練習")
        with connect() as db:
            self.assertNotEqual(interview.order(db, "research", date.today())[0], "oral2")
            self.assertEqual(interview.order(db, "research", date.today()+timedelta(days=1))[0], "oral2")

    def test_retry(self):
        interview.Interview(self.app, "risk", key="oral11")
        self.speak()
        self.complete()
        self.app.progress()
        self.click("面接の記録")
        self.click("この問いに再挑戦")
        self.assertIn(interview.lookup("oral11").prompt, self.labels())
        self.assertTrue(self.app.busy)

    def test_english(self):
        self.click("模擬面接")
        self.click("英語の研究面接")
        self.speak()
        self.click("説明できた")
        self.assertIn(interview.ENGLISH[0][1], self.labels())
        self.click("追加回答を終える")
        self.click("追加は要練習")
        with connect() as db:
            self.assertFalse(history(db))
            self.assertEqual(interview.rows(db)[0]["qid"], "researchtalk1")
            for key in interview.TRACKS["english"][1]:
                self.assertEqual(interview.lookup(key).subject, "english")
                self.assertIsNone(interview.related_note(db, key))
