from kit.db import home
from kit.commands.custom import SAMPLE
from tests.base import Case


class Custom(Case):
    def test_add(self):
        self.cli("custom", "--init")
        self.assertIn("正解", self.cli("practice", "my1", answers=["1"]))
        self.cli("custom", "--init", code=1)
        file = home() / "questions.txt"
        for key in ["v-linear-1", "warm1"]:
            file.write_text(SAMPLE.replace("my1", key), encoding="utf-8")
            self.cli("custom", code=1)
        file.write_text("broken", encoding="utf-8")
        self.assertIn("1行目", self.cli("custom", code=1))
