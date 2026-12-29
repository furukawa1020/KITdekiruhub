import os
import unittest
from datetime import date, timedelta

from kit.db import connect
from kit.exam import notebook as notes, question
from kit.history import record
from tests.gui import Window


@unittest.skipUnless(os.environ.get("DISPLAY") or os.name == "nt", "Tk display required")
class Notebook(Window):
    def record(self, key="solve", ok=False, helped=False, ago=0, seconds=32):
        q = question(f"v-x-{key}-1")
        with connect() as db:
            record(db, q, ok, helped, seconds, day=date.today()-timedelta(days=ago))
        return q

    def test_collect(self):
        self.record()
        self.record()
        self.record("power", True, True)
        self.record("cache", True)
        self.app.progress()
        self.click("数値問題の復習ノート")
        self.assertIn("対象　2問", self.labels())
        self.assertFalse(any("直接マップ" in x for x in self.labels()))

    def test_blank(self):
        q = self.record()
        notes.show(self.app)
        self.assertNotIn(q.why,self.labels())
        self.click("白紙から再挑戦")
        self.assertEqual(self.app.session.current,q)
        self.assertEqual(self.app.answer.get(),"")

    def test_retention(self):
        self.record(ago=2)
        self.record(ok=True, ago=2)
        self.record("cache", ago=1)
        self.record("cache", True)
        notes.show(self.app)
        self.assertTrue(any("仮合格" in x for x in self.labels() if "連立方程式" in x))
        self.click("定着した問題　1問")
        self.assertTrue(any("直接マップ" in x for x in self.labels()))
        self.record("cache", True, True)
        notes.show(self.app)
        self.assertIn("対象　2問", self.labels())

    def test_memo(self):
        from tkinter.ttk import Combobox
        from tests.test_daily_coach import widgets
        q = self.record()
        notes.show(self.app)
        self.click("原因とメモ")
        next(w for w in widgets(self.app.body) if isinstance(w,Combobox)).set("計算ミス")
        memo = self.entries()[0]
        memo.insert(0,"あ"*201)
        self.click("ノートを保存")
        self.assertIn("メモは200字以内です。",self.labels())
        memo.delete(0,"end")
        memo.insert(0,"符号を確認する")
        self.click("ノートを保存")
        self.assertIn("計算ミス　符号を確認する",self.labels())
        with connect() as db:
            self.assertEqual(notes.notes(db)[q.id],("計算ミス","符号を確認する"))

    def test_subject(self):
        from tkinter.ttk import Combobox
        from tests.test_daily_coach import widgets
        self.record()
        self.record("cache")
        notes.show(self.app)
        for index,count in ((1,1),(0,2)):
            field = next(w for w in widgets(self.app.body) if isinstance(w,Combobox))
            field.current(index)
            field.event_generate("<<ComboboxSelected>>")
            self.root.update()
            self.assertIn(f"対象　{count}問", self.labels())

    def test_reason(self):
        q = self.record()
        self.record("power")
        self.record("cache")
        with connect() as db:
            notes.notes(db)
            db.execute("INSERT INTO numeric_notes VALUES(?,?,?)",(q.id,"計算ミス","確認"))
        notes.show(self.app, subject="linear",reason="未分類")
        self.assertIn("対象　1問",self.labels())
        self.assertTrue(any("固有値" in x for x in self.labels()))
        notes.show(self.app, reason="計算ミス")
        self.assertIn("計算ミス　確認",self.labels())

    def test_due(self):
        self.record(ago=1)
        self.record(ok=True,ago=1)
        self.record("power")
        self.record("cache",ago=3)
        notes.show(self.app)
        self.click("今日までの復習　2問")
        self.assertIn("対象　2問",self.labels())
        self.assertFalse(any("固有値" in s for s in self.labels()))
        self.assertIn("次の復習　"+str(date.today()),self.labels())
        self.click("期限を問わず表示")
        self.assertIn("対象　3問",self.labels())

    def test_other(self):
        from kit.exam.timed import mark
        from kit.exam.plan import fresh
        original = self.record()
        with connect() as db:
            second = fresh("solve",notes.history(db))
            mark(db,[second])
        notes.show(self.app)
        self.click("同じテーマの別問題")
        q = self.app.session.current
        self.assertNotIn(q.prompt,(original.prompt,second.prompt))
        self.assertEqual(notes.parse(q.id)[0],"solve")

    def test_details(self):
        self.record(seconds=120)
        self.record(ok=True,helped=True,seconds=70)
        self.record(ok=True, seconds=45)
        notes.show(self.app)
        self.click("つまずき 2回")
        for s in ("誤答　120秒","支援あり　70秒","自力正解　45秒"):
            self.assertTrue(any(s in x for x in self.labels()))
        self.click("ノートに戻る")
        self.assertIn("対象　1問", self.labels())

    def test_home(self):
        self.record(ago=2)
        self.record("cache")
        self.app.home()
        self.click("数値問題の復習　1問")
        self.assertIn("対象　1問",self.labels())
        self.click("白紙から再挑戦")
        self.app.answer.insert(0,self.app.session.current.answers[0])
        self.click("採点する")
        self.app.home()
        from tests.test_daily_coach import widgets
        self.assertFalse(any(w.winfo_class()=="Button" and w["text"].startswith("数値問題の復習　")
                             for w in widgets(self.app.body)))
