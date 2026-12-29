from unittest import TestCase
from kit.training.bugs import check


class Bugs(TestCase):
    def verify(self, key, counter, expected, actual, ordinary, invalid):
        result = check(key, counter, str(expected))
        self.assertTrue(result.solved)
        self.assertEqual(result.actual, actual)
        self.assertFalse(check(key, counter, str(actual)).solved)
        self.assertFalse(check(key, ordinary, "0").broken)
        with self.assertRaises(ValueError):
            check(key, invalid, "1")

    def test_scan(self):
        self.verify("scan", "-7 -1", -1, 0, "-1 1", "")
        for raw in ("1 200", "abc", "0 "*14, "0"*200):
            with self.assertRaises(ValueError):
                check("scan", raw, "0")
        with self.assertRaises(ValueError):
            check("scan", "-2", "")

    def test_pairs(self):
        self.verify("hash", "3 3 3 3", 6, 3, "1 1 2", "2")

    def test_prefix(self):
        self.verify("prefix", "2 2 0 5", 5, 0, "1 2 0 4", "0 2 1 1")

    def test_bound(self):
        self.verify("binary", "2 1 2 2 4", 1, 3, "1 2 3", "2 3 1")

    def test_knapsack(self):
        self.verify("dp", "6 2 3", 3, 9, "3 2 3", "4 0 3")

    def test_meetings(self):
        self.verify("heap", "0 3 3 4", 1, 2, "0 3 1 4", "2 3 1 4")

    def test_window(self):
        self.verify("window", "abba", 2, 3, "abcde", "abC")

    def test_graph(self):
        self.verify("paths", "4 2 3 3 4 4 2", 0, 1, "3 1 2 2 3 3 1", "4 1 2 3")

    def test_reuse(self):
        self.verify("reuse", '6 3 1', 0, 1, '6 3 3', '4')

    def test_empty_prefix(self):
        self.verify("empty_prefix", '2 -2 0', 3, 1, '2 3 -3', '')

    def test_nonempty(self):
        self.verify("nonempty", '-7 -1', -1, 0, '-1 2', '-100')

    def test_parentheses(self):
        self.verify("parentheses", ')(', 0, 1, '(())', '(x)')

    def test_last_window(self):
        self.verify("last_window", '2 1 2 3', 5, 3, '2 2 3', '3 2 1')

    def test_rounding(self):
        self.verify("rounding", '4 5', 2, 1, '3 6', '0 1')

    def test_early(self):
        self.verify("early", '0 6 1 3 3 4', 2, 1, '0 1 1 3', '1 3 4')

    def test_strict(self):
        self.verify("strict", '1 1 2', 2, 3, '3 2 1', '')

    def test_discard(self):
        self.verify("discard", '2 -3 1 2', 3, -2, '1 0', '0 2')

    def test_hops(self):
        self.verify("hops", '6 1 2', 3, 6, '3 1 2', '2 1 -1')

    def test_overlap(self):
        self.verify("overlap", 'aaaa aa', 3, 2, 'abcd bc', 'AB b')

    def test_duplicate(self):
        self.verify("duplicate", '2 1 2 2', 1, 2, '0 1 2', '2 3 1')


from tests.base import Case


class BugLog(Case):
    def test_log(self):
        from kit.db import connect
        from kit.training.lab import save, stats, next_task
        with connect() as db:
            self.assertEqual(next_task(db), "scan")
            for data, guess in [("1", "1"), ("-1", "0"), ("-2", "-2")]:
                save(db, "scan", check("scan", data, guess))
            self.assertEqual(stats(db)["scan"], (3, 2, 1))
            self.assertNotEqual(next_task(db), "scan")

    def test_link(self):
        from datetime import date
        from kit.db import connect
        from kit.training.lab import related, TASKS
        from kit.training.skills import skill
        from kit.training.exposure import opened
        from kit.bank import bank
        with connect() as db:
            for key in TASKS:
                q, caption = related(db, key)
                self.assertEqual(skill(q.id, q.subject), TASKS[key].skill)
                self.assertIn("未表示", caption)
            for q in bank().values():
                if q.subject == "code":
                    opened(db, q, date.today())
            self.assertIn("既習", related(db, "window")[1])
