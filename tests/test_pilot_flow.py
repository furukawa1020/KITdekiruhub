"""Exercise the desktop callbacks with real scoring and storage, even without X."""
from datetime import date
from unittest.mock import Mock, patch

from kit.db import connect
from kit.desktop import Desktop
from kit.exam import dashboard, lessons, pilot
from kit.history import history
from tests.base import Case


class Flow(Case):
    def setUp(self):
        super().setUp()
        self.buttons = {}
        self.app = Desktop.__new__(Desktop)
        self.app.root = Mock()
        self.app.drafts = {}
        self.app.screen = self.screen
        self.app.home = Mock()

        def button(parent, text, action, *args, **kwargs):
            self.buttons[text] = action
            return Mock()

        def entry(*args, **kwargs):
            self.field = field = Mock()
            field.__getitem__ = lambda widget, name: "normal"
            return field

        self.enterContext(patch("kit.desktop.button", side_effect=button))
        self.enterContext(patch("kit.desktop.entry", side_effect=entry))
        for name in ("kit.desktop.frame", "kit.desktop.rule", "kit.desktop.label",
                     "kit.desktop.tk.StringVar", "kit.desktop.tk.Radiobutton",
                     "tkinter.ttk.Combobox", "kit.training.clock.track"):
            self.enterContext(patch(name))

    def screen(self, *args):
        self.buttons.clear()
        return Mock()

    def click(self, prefix):
        keys = [name for name in self.buttons if name.startswith(prefix)]
        self.assertEqual(len(keys), 1, (prefix, self.buttons.keys()))
        self.buttons[keys[0]]()

    def submit(self, value):
        self.field.get.return_value = str(value)
        self.click("採点する")

    def test_from_home_to_transfer(self):
        dashboard.shortcut(self.app, Mock(), date.today())
        self.click("1問開始")
        original = self.app.session.current
        self.click("ヒント")
        self.click("中断して保存")
        self.click("続きから")
        self.assertTrue(self.app.session.helped)
        self.assertEqual(original, self.app.session.current)
        self.submit(original.answers[0])
        self.click("途中式を確かめる")
        self.field.get.return_value = "1/0"
        self.click("途中式を採点")
        self.field.get.return_value = "-999999"
        self.click("途中式を採点")
        self.click("院試Agentに戻る")
        self.click("途中式の続き")
        tasks = lessons.steps(original.id)
        for i, task in enumerate(tasks, 1):
            self.field.get.return_value = str(task.answer)
            self.click("途中式を採点")
            self.click("次の手順へ" if i < len(tasks) else "補習を終える")
        self.click("別の条件で自力確認")
        other = self.app.session.current
        self.assertNotEqual(original.prompt, other.prompt)
        self.assertEqual(original.subject, other.subject)
        self.submit(other.answers[0])
        self.click("ここで終了")
        self.click("学習の偏りと復習予定")
        self.click("計画に戻る")
        with connect() as db:
            self.assertEqual([r["helped"] for r in history(db)], [1, 0])
            self.assertEqual(lessons.progress(db, original.id), (len(tasks), 1))
            self.assertFalse(pilot.pending(db, date.today()))

    def test_message_and_rest(self):
        self.app.message = Mock()
        self.app.message.get.return_value = "院試のリスクを５分"
        self.app.request()
        self.click("先頭のテーマを今日は保留")
        self.click("保留を解除")
        self.click("今日は院試を休む")
        self.assertNotIn("この1問を始める", self.buttons)
        self.click("今日の休止を解除")
        self.click("この1問を始める")
        self.assertEqual(self.app.session.current.subject, "risk")
        self.submit("-1000000")
        self.assertFalse(any(k.startswith("次へ") for k in self.buttons))

    def test_integrated_path(self):
        from kit.exam import cross, pairs, rounds
        with connect() as db:
            cross.defaults(db, cross.Plan(15, quiet=True))
        dashboard.shortcut(self.app, Mock(), date.today())
        self.click("総合おまかせ")
        self.click("この課題を開始")
        q = self.app.session.current
        self.click("ヒント")
        self.click("中断して保存")
        self.click("再開　")
        self.assertTrue(self.app.session.helped)
        self.submit(q.answers[0])
        self.click("総合の振り返り")
        self.click("総合おまかせへ")
        self.click("二段階演習のテーマ")
        self.click("確率統計")
        fields = [Mock(), Mock()]
        with patch("kit.desktop.entry", side_effect=fields):
            self.click("集団の合併")
        fields[0].get.return_value = "1610"
        fields[1].get.return_value = "1615/26"
        self.click("2問を採点")
        self.click("総合の振り返り")
        with connect() as db:
            self.assertEqual(rounds.counts(db, date.today()), {"支援あり": 1})
            self.assertEqual(pairs.first_pass(pairs.records(db, date.today())), {"prob": [1, 1, 0]})
