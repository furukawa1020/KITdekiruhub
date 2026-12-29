import os
import unittest
from datetime import date, timedelta

from kit.db import connect
from kit.exam import builder, timed, TOPICS, question
from kit.history import record
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name=="nt","Tk display required")
class Builder(Window):

    def test_mix(self):
        for bad in ([],["power"]*2,list(TOPICS)[:9],["unknown"]):
            with self.assertRaises(ValueError):
                builder.duration(bad)
        timed.menu(self.app)
        self.click("テーマを選んで模試を作る")
        self.click("選んだ模試を開始")
        self.assertIn("異なるテーマを1〜8個選んでください。",self.labels())
        view = builder.Builder(self.app)
        view.select(["power","lru"])
        self.click("この内容で開始")
        self.click("問2")
        self.click("全問を提出")
        with connect() as db:
            self.assertEqual(timed.exams(db)[0]["kind"],"custom")
            self.assertEqual(timed.exams(db)[0]["total"],2)
        self.click("模試の成績を見る")
        self.assertTrue(any("オリジナル" in s for s in self.labels()))

    def test_minutes(self):
        view = builder.Builder(self.app)
        view.select(["power"])
        self.assertEqual(view.limit(),4)
        for bad in ["0","121","-3","1.5"]:
            view.minutes.delete(0,"end")
            view.minutes.insert(0,bad)
            self.click("選んだ模試を開始")
            self.assertIn("制限時間は1〜120分です。", self.labels())
        view.minutes.delete(0,"end")
        view.minutes.insert(0,"１０")
        view.refresh()
        self.assertIn("目安との差 +6分",view.summary["text"])
        view.start()
        self.assertTrue(any("全体で 10 分" in x for x in self.labels()))
