from datetime import date
from kit.db import connect
from kit.commands.targets import save
from kit.commands.subjects import replace
from kit.priority import priority
from tests.base import Case


class Priority(Case):
    def test_overlap(self):
        with connect() as db:
            for name, day, config in [
                ("A", None, {"english": 40, "logic": 40}),
                ("B", "2030-01-03", {"english": 1, "oral": 1}),
                ("C", "2029-01-01", {"trace": 100}),
            ]:
                save(db, name, day)
                replace(db, name, config)
            weights = priority(db, date(2030, 1, 1))
            self.assertNotIn("trace", weights)
            self.assertAlmostEqual(weights["english"], 0.5)
            self.assertGreater(weights["oral"], weights["logic"])
