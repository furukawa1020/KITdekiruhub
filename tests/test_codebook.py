from kit.commands.codebook import CASES
from kit.bank import lookup
from tests.base import Case


class Codebook(Case):
    def test_tasks(self):
        for key, cases in CASES.items():
            self.assertGreaterEqual(len(cases), 4)
            self.assertIn(cases[0][0], self.cli("code", key))
            self.assertIn(lookup(key).why, self.cli("code", key, "--hint", "2"))
            self.assertNotIn(lookup(key).why, self.cli("code", key))
