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

    def test_weak(self):
        view = builder.Builder(self.app)
        self.click("苦手から選ぶ")
        self.assertFalse(view.keys())
        with connect() as db:
            record(db,question("v-x-lru-0"),False,day=date.today()-timedelta(days=1))
            record(db,question("v-x-power-1"),True)
            record(db,question("v-x-solve-1"),True,True)
            self.assertEqual(builder.weak(db,date.today()),["lru","solve"])
        self.click("苦手から選ぶ")
        self.assertEqual(set(view.keys()),{"solve","lru"})
        self.click("選択を解除")
        self.assertEqual(view.keys(),[])

    def test_risk(self):
        view = builder.Builder(self.app)
        self.click("リスク評価をすべて")
        self.assertEqual(len(view.keys()),6)
        self.assertIn("failover",view.keys())
        self.click("選んだ模試を開始")
        self.click("問6")
        self.click("全問を提出")
        self.assertIn("オリジナル　0 / 6 問正解",self.labels())

    def test_presets(self):
        view = builder.Builder(self.app)
        view.select(["power","cache"])
        view.minutes.insert(0,"16")
        view.name.insert(0,"直前演習")
        self.click("名前を付けて保存")
        view = builder.Builder(self.app)
        view.saved.set("直前演習")
        self.click("保存した模試を開く")
        self.assertEqual(view.limit(),16)
        self.assertEqual(set(view.keys()),{"power","cache"})
        with connect() as db:
            with self.assertRaises(ValueError):
                builder.save(db,"直前演習",["solve"],5)
            first = builder.choose(db,view.keys())
            timed.mark(db,first)
            second = builder.choose(db,view.keys())
            self.assertTrue(all(a.prompt!=b.prompt for a,b in zip(first,second)))

    def test_composition(self):
        settings = [(["power","cache"],8),(["power","cache"],9),
                    (["solve","cache"],8),(["cache","power"],8)]
        for keys,limit in settings:
            with connect() as db:
                sheet = timed.Sheet(db,"custom",keys=keys,limit=limit)
            if keys[0]=="cache":
                sheet.edit(sheet.items[0].answers[0])
            sheet.finish()
        with connect() as db:
            self.assertEqual([d for _,d in timed.trends(timed.exams(db))],[None,None,None,1])
        timed.progress(self.app,"custom")
        self.assertTrue(any("制限 9分" in s for s in self.labels()))

    def test_detail(self):
        with connect() as db:
            sheet = timed.Sheet(db,"math")
        sheet.edit("1/0")
        sheet.index = 1
        sheet.edit(sheet.items[1].answers[0])
        sheet.finish()
        with connect() as db:
            rows = timed.questions(db,sheet.exam_id)
            self.assertEqual([r["correct"] for r in rows],[0,1,None])
            self.assertFalse({"answer","raw"} & set(rows[0].keys()))
        timed.progress(self.app)
        self.click("設問別の結果")
        self.assertTrue(any(s.startswith("問3") and "未提出" in s for s in self.labels()))
        self.click("この設問を解き直す")
        self.assertEqual(self.app.session.current,sheet.items[0])
        self.assertEqual(self.app.answer.get(),"")
        with connect() as db:
            db.execute("INSERT INTO numeric_exams VALUES(99,'2026-01-01','math',0,3,0,0)")
            older = timed.exams(db)[-1]
        timed.detail(self.app,older)
        self.assertIn("この回には設問別の記録がありません。",self.labels())

    def test_preserve_practice_set(self):
        from kit.exam import session, plan
        with connect() as db:
            run = session.create(db,date.today(),10,plan.propose(db,date.today(),10))
            before = session.pending(db,date.today())
            sheet = timed.Sheet(db,"risk")
        sheet.finish()
        with connect() as db:
            self.assertEqual(session.pending(db,date.today()),before)
            self.assertIn(run,before)
            self.assertEqual(len(timed.questions(db,sheet.exam_id)),3)

    def test_timing(self):
        clock = [0.0]
        view = timed.Exam(self.app,"custom",now=lambda:clock[0],keys=["lru","power"],limit=10)
        clock[0] = 100
        view.goto(1)
        clock[0] += 31
        view.goto(0)
        clock[0] += 159
        view.finish()
        with connect() as db:
            rows = timed.questions(db,view.sheet.exam_id)
            self.assertEqual([r["seconds"] for r in rows],[259,31])
            self.assertTrue(all(r["correct"] is None for r in rows))
        self.assertTrue(any("目安を19秒超過" in x for x in self.labels()))
        self.click("模試の成績を見る")
        self.click("設問別の結果")
        self.assertTrue(any("所要 0分31秒" in x for x in self.labels()))

    def test_repeat(self):
        view = timed.Exam(self.app,"custom",keys=["power","cache","solve"])
        view.field.insert(0,view.sheet.items[0].answers[0])
        view.goto(1)
        view.field.insert(0,"1/0")
        view.finish()
        self.click("模試の成績を見る")
        self.click("設問別の結果")
        self.click("失点だけ再受験　2問・6分")
        self.assertIn(view.sheet.items[1].prompt,self.labels())
        self.assertEqual(self.entries()[0].get(),"")
        self.click("次の設問")
        self.assertIn(view.sheet.items[2].prompt,self.labels())
        self.click("全問を提出")
        with connect() as db:
            self.assertEqual([(r["kind"],r["score"]) for r in timed.exams(db)],
                             [("custom",1),("retry",0)])
            retried = timed.questions(db,view.sheet.exam_id+1)
            self.assertEqual([r["qid"] for r in retried],[q.id for q in view.sheet.items[1:]])

    def test_followup(self):
        from kit.exam.after_exam import suggestion
        today = date.today()
        view = timed.Exam(self.app,"math")
        view.field.insert(0,"1/0")
        view.finish()
        self.assertTrue(any("未提出だった" in s for s in self.labels()))
        self.app.home()
        self.click("模試の次の1問を解く")
        self.assertEqual(self.app.session.current,view.sheet.items[1])
        self.assertEqual(self.app.answer.get(),"")
        self.app.answer.insert(0,self.app.session.current.answers[0])
        self.click("採点する")
        with connect() as db:
            self.assertIsNone(suggestion(db,today))
        for mode,marker in [("wrong","間違えた"),("slow","目安より"),("passed","全問正解")]:
            with connect() as db:
                s = timed.Sheet(db,"custom",keys=["cache","lru"],now=lambda:0)
            for i,q in enumerate(s.items):
                s.index = i
                s.edit("1/0" if mode=="wrong" and i==1 else q.answers[0])
            if mode=="slow":
                s.times[0] = 185
            s.finish()
            with connect() as db:
                q,reason = suggestion(db,today)
                self.assertIn(marker,reason)
                if mode=="wrong":
                    self.assertEqual(q,s.items[1])
                else:
                    self.assertNotIn(q.prompt,[v.prompt for v in s.items])
                self.assertIsNone(suggestion(db,today+timedelta(days=7)))
