from unittest import TestCase
from kit.commands.codebook import CASES
from kit.training.stress import extra


class Stress(TestCase):
    def test_all_tasks(self):
        for key in CASES:
            seed, batch = extra(key, 333)
            self.assertEqual(extra(key, seed)[1], batch)
            self.assertEqual(len(dict(batch)), 5)
            self.assertTrue(set(dict(batch)).isdisjoint(dict(CASES[key])))
        with self.assertRaises(ValueError):
            extra("code1", 1, 0)
