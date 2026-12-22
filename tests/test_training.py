from kit.bank import bank, lookup
from kit.training.skills import by_skill, name, skill
from tests.base import Case


class Training(Case):
    def test_category(self):
        groups = by_skill(bank().values())
        self.assertIn(lookup("code2"), groups["hash"])
        self.assertIn(lookup("warm2"), groups["grammar"])
        self.assertEqual(name(skill("own", "english")), "英語")
