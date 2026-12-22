from kit.commands.profiles import TRACKS
from tests.base import Case


class Setup(Case):
    def test_preserve(self):
        out = self.cli("setup", answers=["1,2,3", "", "2030-08-01", "", "25"])
        self.assertEqual(out.count("日程未定"), 2)
        self.cli("weights", TRACKS["risk"][0], "oral=1")
        self.cli("setup", answers=["2", "", ""])
        self.assertIn("2030-08-01", self.cli("target"))
        self.assertIn("×1", self.cli("weights", TRACKS["risk"][0]))
        self.assertIn("25分", self.cli("budget"))
        self.cli("setup", answers=["4"], code=1)
