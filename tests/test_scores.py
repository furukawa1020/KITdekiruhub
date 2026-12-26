from tests.base import Case


class Scores(Case):
    def test_scales(self):
        self.cli("scores", "A", "61", "--goal", "80", "--date", "2027-01-04")
        self.cli("scores", "B", "5")
        out = self.cli("scores", "A", "52", "--date", "2026-01-03")
        self.assertIn("前回比 +9", out)
        self.assertIn("目標まで 19", out)
        self.cli("scores", "A", "nan", code=1)

    def test_invalid_date_is_atomic(self):
        from kit.commands.scores import load, update
        from kit.db import connect
        with connect() as db:
            update(db, "practice", 5, 6)
            for value, day in [(float("inf"), None), (7, "2030-02-30")]:
                with self.assertRaises(ValueError):
                    update(db, "practice", value, 10, day)
            self.assertEqual(load(db, "practice")[1], 6)
        self.assertIn("目標まで 1", self.cli("scores", "practice"))
