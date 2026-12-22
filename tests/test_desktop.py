import os
import unittest

from kit.db import connect
from kit.history import history
from tests.base import Case


@unittest.skipUnless(os.environ.get("DISPLAY"), "Tk display required")
class DesktopTest(Case):
    def setUp(self):
        super().setUp()
        import tkinter as tk
        from kit.desktop import Desktop
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = Desktop(self.root)
        self.root.update()

    def test_launch_quiz(self):
        app = self.app
        app.settings()
        app.save_settings()
        self.assertEqual(len(self.cli("target").splitlines()), 3)
        app.message.insert(0, "英語を5分")
        app.request()
        app.hint()
        app.answer.insert(0, app.session.current.answers[0])
        app.submit()
        with connect() as db:
            self.assertTrue(history(db)[0]["helped"])
        app.home()
        app.message.insert(0, "リスクの面接")
        app.request()
        app.rubric()
        app.submit(True)
        self.assertIn("自己評価", self.cli("history"))
        app.progress()
        self.root.update()
        self.assertEqual(app.page, "学習記録")

    def test_pause_track(self):
        from kit.commands.targets import active
        from kit.commands.profiles import TRACKS
        app = self.app
        app.settings()
        app.save_settings()
        app.settings()
        app.tracks["risk"][0].set(False)
        app.save_settings()
        with connect() as db:
            self.assertNotIn(TRACKS["risk"][0], dict(active(db)))
        app.settings()
        self.assertFalse(app.tracks["risk"][0].get())

    def test_notification(self):
        alerts = self.app.alerts
        alerts.settings()
        alerts.save(True)
        self.assertTrue(alerts.enabled)
        alerts.show(test=True)
        self.root.update()
        self.assertIsNotNone(alerts.popup)
        alerts.start()
        self.assertIsNone(alerts.popup)
        self.assertTrue(self.app.busy)
        alerts.settings()
        alerts.save(False)
        self.assertFalse(alerts.enabled)
