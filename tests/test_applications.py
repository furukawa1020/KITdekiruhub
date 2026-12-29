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

    def test_school(self):
        from kit.commands.targets import save
        key = self.seed()
        with connect() as db:
            save(db,"A大学")
            tasks.save(db,"成績証明書",str(date.today()),school="A大学")
            self.assertEqual(len(tasks.list_tasks(db)),2)
            self.assertEqual(tasks.list_tasks(db,school="")[0]["id"],key)
            self.assertEqual(tasks.schools(db),["A大学"])
        tasks.show(self.app,school="A大学")
        self.assertIn("未完了　1件",self.labels())
        self.click("完了にする")
        self.assertIn("未完了　0件",self.labels())

    def test_offset(self):
        from kit.commands.targets import save
        with connect() as db:
            save(db,"A大学","2028-03-01")
            self.assertEqual(str(tasks.prepare(db,"A大学","1")),"2028-02-29")
            for key,n in [("","1"),("A大学","-1")]:
                with self.assertRaises(ValueError):
                    tasks.prepare(db,key,n)
        tasks.form(self.app,default="A大学")
        self.click("日前を期限欄に入れる")
        self.assertEqual(self.entries()[1].get(),"2028-02-16")
        with connect() as db:
            self.assertFalse(due(db))

    def test_memo(self):
        from tkinter.ttk import Combobox
        from tests.test_daily_coach import widgets
        self.seed()
        tasks.show(self.app)
        self.click("手続きを編集")
        fields = [w for w in widgets(self.app.body) if isinstance(w,Combobox)]
        fields[-1].set("郵送")
        self.entries()[-1].insert(0,"消印日を確認")
        self.click("手続きを保存")
        self.assertIn("提出方法　郵送",self.labels())
        self.assertIn("消印日を確認",self.labels())
        self.click("手続きを編集")
        self.assertEqual(self.entries()[-1].get(),"消印日を確認")

    def test_urgency(self):
        for d in [-1,0,7,8]:
            self.seed(str(d),d)
        tasks.show(self.app)
        for text in ("期限超過","1日経過","本日","今日が期限","7日以内","あと7日","8日以降"):
            self.assertIn(text,self.labels())
        self.click("完了にする")
        self.assertNotIn("期限超過",self.labels())

    def test_home(self):
        self.seed("至急",-1)
        self.seed("今週",7)
        self.seed("来月",28)
        self.app.home()
        self.click("直近の手続き　2件")
        self.assertNotIn("8日以降",self.labels())
        self.click("完了にする")
        self.assertIn("未完了　1件",self.labels())
        self.click("全期間に戻す")
        self.assertIn("8日以降",self.labels())

    def test_popup(self):
        from tests.test_daily_coach import widgets
        self.seed("事務室に提出")
        alerts = self.app.alerts
        alerts.show(test=True)
        controls = [w for w in widgets(alerts.popup) if "text" in w.keys()]
        self.assertFalse(any("事務室" in w["text"] for w in controls))
        next(w for w in controls if w["text"]=="直近の手続き　1件").invoke()
        self.assertIn("出願の手続き",self.labels())
        self.assertIsNone(alerts.popup)
        tasks.form(self.app)
        alerts.deadlines()
        self.assertTrue(self.app.busy)
        self.assertIn("期限を入力",self.labels())

    def test_export(self):
        from unittest.mock import patch
        from pathlib import Path
        self.seed("完了")
        self.cli("deadline","--done","1")
        with connect() as db:
            tasks.save(db,"A,B;"+"申請"*38,"2031-10-01",school="A大学",memo="メモは外に出さない")
            rows = tasks.list_tasks(db)+tasks.list_tasks(db,True)
        ics = tasks.calendar(rows)
        self.assertEqual(ics.count("BEGIN:VEVENT"),1)
        for text in ("完了","メモ","A大学"):
            self.assertNotIn(text,ics)
        for text in ("TRIGGER:-P1D","DTSTART;VALUE=DATE:20311001",r"A\,B\;"):
            self.assertIn(text,ics)
        self.assertTrue(all(len(line.encode())<=75 for line in ics.splitlines()))
        path = Path(self.folder)/"out.ics"
        with patch("tkinter.filedialog.asksaveasfilename",return_value=path), patch("tkinter.messagebox.showinfo"), patch("tkinter.messagebox.showwarning") as warn:
            tasks.export(self.app,rows)
            content = path.read_bytes()
            tasks.export(self.app,[])
            self.assertEqual(path.read_bytes(),content)
            warn.assert_called_once()
