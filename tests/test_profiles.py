from kit.commands.profiles import TRACKS
from tests.base import Case


class Profiles(Case):
    def test_three(self):
        for key in TRACKS:
            self.assertIn("2027年度", self.cli("profile", key))
        self.assertEqual(len(self.cli("target").splitlines()), 3)
        name = TRACKS["risk"][0]
        self.assertIn("×40", self.cli("weights", name))
        self.cli("weights", name, "oral=9")
        self.cli("profile", "risk", "2030-01-01")
        self.assertIn("×9", self.cli("weights", name))
