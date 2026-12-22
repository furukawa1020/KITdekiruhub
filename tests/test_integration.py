import os
from datetime import date, timedelta
from pathlib import Path
import sqlite3
import subprocess
import sys
from unittest import TestCase

from kit.db import home
from kit.bank import lookup
from kit.commands.review import schedule
from kit.db import connect
from kit.history import history, record
from tests.base import Case


ROOT = Path(__file__).resolve().parents[1]


class EndToEnd(Case):
    def kit(self, *args, lines=""):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "kit", *args], input=lines, cwd=ROOT,
            capture_output=True, encoding="utf-8", timeout=15,
            env={**os.environ, "KIT_HOME": self.folder},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_next_day(self):
        self.kit("setup", lines="1,2,3\n\n\n\n25\n")
        self.assertIn("25分", self.kit())
        self.kit("practice", "warm2", lines="is\n")
        self.assertIn("warm2", self.kit("review", "--all"))
        self.assertNotIn("warm2", self.kit("today"))
        yesterday = date.today() - timedelta(days=1)
        db = sqlite3.connect(home() / "coach.sqlite3")
        with db:
            db.execute("UPDATE attempts SET day=?", (str(yesterday),))
        db.close()
        self.assertIn("warm2", self.kit("today", "--quick"))
        self.assertIn("正解", self.kit("review", "--start", lines="are\n"))
        self.assertIn("自力", self.kit("history", "--limit", "1"))
        self.assertNotIn("warm2", self.kit("review"))

    def test_repeated_practice(self):
        with connect() as db:
            for _ in range(10):
                record(db, lookup("warm1"), True)
            self.assertEqual(schedule(history(db))["warm1"], date.today()+timedelta(days=2))

    def test_three_tracks(self):
        self.kit("setup", lines="1,2,3\n\n\n\n25\n")
        self.assertIn("線形代数", self.kit("today", "--focus", "linear", "--quick"))
        self.assertIn("口述", self.kit("tsukuba", lines="\n\n\n1\n1\n0\n1\n"))
        self.assertIn("得点 0/3", self.kit("written", lines="\n\n\n"))
        self.assertIn("追加質問", self.kit("oral", "--risk", "--count", "1", lines="\n2\n\n"))
        self.assertIn("8回", self.kit("report"))


class Repository(TestCase):
    def test_source_formats(self):
        forbidden = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".mts", ".cts",
                     ".tsx", ".html", ".htm", ".xhtml", ".css", ".scss", ".less"}
        for path in ROOT.rglob("*"):
            if not {".git", ".venv", "private"}.intersection(path.parts):
                self.assertNotIn(path.suffix.lower(), forbidden, path)
