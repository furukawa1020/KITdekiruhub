import os
import unittest
from datetime import date

from kit.db import connect
from kit.training import academic, coach
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class ResearchEnglish(Window):
    def exercise(self, name):
        questions = academic.LESSONS[name]
        view = academic.Round(self.app, name)
        for i, (prompt, choices, why) in enumerate(questions):
            self.assertIn(prompt, self.labels())
            self.assertNotIn(why, self.labels())
            self.click(choices[1 if i==0 else 0])
            view.answer(2)
            self.assertIn(why, self.labels())
            self.assertIn("正答　"+choices[0], self.labels())
            if i<2:
                self.click("次の英文へ")
        self.assertIn("今回の正解　2 / 3 問", self.labels())
        self.click("誤答だけ復習")
        self.click(questions[0][1][0])
        self.assertIn("今回の正解　1 / 1 問", self.labels())
        self.click("研究英語の一覧へ")
        self.assertIn(name+"　解答 3/3　正解 3/3", self.labels())
        with connect() as db:
            self.assertEqual(len(academic.records(db)), 4)
            self.assertIn(str(date.today()), coach.activities(db)["english"])

    def test_menu(self):
        from kit.training import hub
        hub.show(self.app)
        self.click("研究英語の3問")
        self.click("3問を始める")
        self.assertTrue(self.app.busy)
        self.click("研究英語の一覧へ")
        with connect() as db:
            self.assertFalse(academic.records(db))

    def test_causal(self):
        self.exercise("相関と因果")

    def test_rates(self):
        self.exercise("割合と増減")

    def test_tense(self):
        self.exercise("研究報告の時制")

    def test_condition(self):
        self.exercise("応募条件と例外")

    def test_reference(self):
        self.exercise("指示語の参照先")

    def test_links(self):
        self.exercise("論理をつなぐ表現")

    def test_mail(self):
        self.exercise("研究室への面談依頼")

    def test_comparison(self):
        self.exercise("評価実験の比較対象")

    def test_limits(self):
        self.exercise("研究の限界と一般化")

    def test_consent(self):
        self.exercise("研究参加とデータ共有")

    def test_reply(self):
        self.exercise("査読コメントへの回答")

    def test_interview(self):
        self.exercise("英語口述の答え方")
