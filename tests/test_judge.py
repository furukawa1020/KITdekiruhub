from pathlib import Path
from kit.commands.judge import check
from tests.base import Case


class Judge(Case):
    def test_verdicts(self):
        path = Path(self.folder) / "solution.py"
        path.write_text("print(sum(i for i in map(int,input().split()) if i%2==0))")
        self.assertIn("通過", self.cli("judge", "code1", str(path)))
        path.write_text("print(0)")
        self.assertIn("不一致", self.cli("judge", "code1", str(path), code=1))
        path.write_text("raise ValueError()")
        self.assertIn("実行エラー", check(path, "", ""))
        path.write_text("import time; time.sleep(3)")
        self.assertEqual(check(path, "", "", .1), "時間超過")
        self.assertEqual(self.cli("history").count("judge"), 2)
