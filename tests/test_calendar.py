from kit.db import home
from tests.base import Case


class Calendar(Case):
    def test_format(self):
        self.cli("target", "院試" * 20, "2099-12-31")
        self.cli("deadline", "2099-01-01", "完了")
        self.cli("deadline", "--done", "1")
        self.cli("deadline", "2099-01-03", "A,B")
        path = home() / "study.ics"
        self.cli("calendar", str(path))
        data = path.read_bytes().decode()
        self.assertIn("DTEND;VALUE=DATE:21000101", data)
        self.assertNotIn("完了", data)
        self.assertIn(r"A\,B", data)
        self.assertIn("院試"*20, data.replace("\r\n ", ""))
        self.assertTrue(all(len(line.encode()) <= 75 for line in data.split("\r\n")))
