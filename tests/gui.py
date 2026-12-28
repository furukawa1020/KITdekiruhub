"""Small helpers for real Tk widget tests with a temporary KIT_HOME."""
import tkinter as tk
from tests.base import Case
from tests.test_daily_coach import widgets


class Window(Case):
    def setUp(self):
        super().setUp()
        from kit.desktop import Desktop
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.app = Desktop(self.root)
        self.errors = []
        self.root.report_callback_exception = lambda *e: self.errors.append(e)
        self.root.update()

    def click(self, text):
        for w in widgets(self.app.body):
            if w.winfo_class() == "Button" and w["text"] == text:
                w.invoke()
                self.root.update()
                self.assertFalse(self.errors)
                return
        self.fail(text)

    def labels(self):
        return [w["text"] for w in widgets(self.app.body) if w.winfo_class() == "Label"]

    def entries(self):
        return [w for w in widgets(self.app.body) if w.winfo_class() == "Entry"]
