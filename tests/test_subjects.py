from tests.base import Case


class Subjects(Case):
    def test_replace(self):
        self.cli("target", "A")
        self.cli("weights", "A", "oral=3", "prob=1")
        for arg in ("prob=-1", "x=4", "oral"):
            self.cli("weights", "A", arg, code=1)
        self.assertIn("×3", self.cli("weights", "A"))
        self.assertNotIn("prob", self.cli("weights", "A", "linear=1"))
