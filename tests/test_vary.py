from fractions import Fraction
from datetime import date, timedelta
from kit.commands.today import plan
from kit.db import connect
from kit.bank import lookup
from kit.variations import variant
from tests.base import Case


class Vary(Case):
    def test_repeat(self):
        for s in ("linear", "analysis", "prob"):
            key = f"v-{s}-9"
            self.assertEqual(variant(key), lookup(key))
        self.assertLessEqual(Fraction(lookup("v-prob-9").answers[0]), 1)
        self.cli("vary", "prob", "--seed", "9", answers=[":a"])
        self.assertIn("v-prob-9", self.cli("review", "--all"))
        with connect() as db:
            tomorrow = plan(db, date.today()+timedelta(days=1), 2)
        self.assertEqual(tomorrow[0][0].id, "v-prob-9")
