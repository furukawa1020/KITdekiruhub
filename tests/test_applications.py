import os
import unittest
from datetime import date, timedelta

from kit.commands.deadlines import due
from kit.db import connect
from kit.exam import applications as tasks
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class Applications(Window):
    def seed(self, name="成績証明書", days=0):
        with connect() as db:
            return tasks.save(db,name,str(date.today()+timedelta(days=days)))

    def test_enroll(self):
        self.app.settings()
        self.click("出願の手続き")
        self.click("期限を登録")
        name,day = self.entries()[:2]
        name.insert(0,"願書提出")
        day.insert(0,"2030-02-29")
        self.click("手続きを保存")
        self.assertTrue(self.app.busy)
        day.delete(0,"end")
        day.insert(0,"2030-02-28")
        self.click("手続きを保存")
        self.assertIn("2030-02-28　願書提出",self.labels())
        self.assertIn("願書提出",self.cli("deadline"))

    def test_toggle(self):
        self.seed()
        tasks.show(self.app)
        self.click("完了にする")
        self.assertNotIn("成績証明書",self.cli("deadline"))
        self.click("完了分を見る")
        self.click("未完了に戻す")
        self.assertIn("成績証明書",self.cli("deadline"))

    def test_edit(self):
        key = self.seed()
        with self.assertRaises(ValueError):
            self.seed()
        tasks.show(self.app)
        self.click("手続きを編集")
        name,day = self.entries()[:2]
        self.assertEqual(name.get(),"成績証明書")
        name.insert("end","を請求")
        day.delete(0,"end")
        day.insert(0,"2031-05-10")
        self.click("手続きを保存")
        with connect() as db:
            self.assertEqual(tuple(due(db)[0]),(key,"2031-05-10","成績証明書を請求",0))
