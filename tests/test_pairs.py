from datetime import date, timedelta
from fractions import Fraction
from unittest.mock import Mock, patch
from kit.db import connect
from kit.exam import pairs
from tests.base import Case


class Pairs(Case):
    day = date.today()

    def setUp(self):
        super().setUp()
        self.db = self.enterContext(connect())

    def check(self, key, expected, seed=0):
        pair = pairs.exercise(key, seed)
        self.assertEqual((pair.first.answer, pair.second.answer), expected)
        self.assertEqual(pair.grade(*map(str, expected)), (True, True))

    def test_all(self):
        from kit.commands.subjects import SUBJECTS
        for key, topic in pairs.TOPICS.items():
            self.assertIn(topic.subject, SUBJECTS)
            for seed in range(20):
                task = pairs.exercise(key, seed)
                self.assertEqual(pairs.exercise(key, seed), task)
                self.assertTrue(task.context and task.first.method and task.second.method)
                answers = str(task.first.answer), str(task.second.answer)
                self.assertEqual(task.grade(*answers), (True, True))
                self.assertEqual(task.grade(answers[0], "-99999"), (True, False))

    def test_pooled(self):
        # seed zero: 9 at 41 and 17 at 73
        self.check("pooled", (1610, Fraction(1615, 26)))
        task = pairs.exercise("pooled", 0)
        with self.assertRaises(ValueError):
            task.grade("", "3")
        self.assertEqual(task.grade("１６１０", "1"), (True, False))

    def log(self, scores, age=0, seed=0, key="pooled"):
        pairs.save(self.db, self.day-timedelta(days=age), key, seed, scores, 60.1)

    def test_time(self):
        from kit.agent import overview
        self.log((True, False))
        self.log((False, True), age=1)
        self.assertEqual(overview(self.db, self.day)["spent"], 2)
        row = pairs.records(self.db, self.day)[-1]
        self.assertEqual(set(row.keys()), {"id", "day", "topic", "seed", "first", "second", "seconds"})
        self.assertEqual(row["seconds"], 61)

    def next_seed(self):
        return pairs.next_seed("pooled", pairs.records(self.db, self.day), self.day)

    def test_due(self):
        self.log((True, False), 1, 7)
        self.log((True, True), 1, 7)
        self.assertEqual(self.next_seed(), 7)
        self.log((True, True), 0, 7)
        self.assertIsNone(self.next_seed())

    def test_new_case(self):
        self.log((False, True), 6)
        self.log((True, True), 4)
        self.assertIsNotNone(self.next_seed())
        self.assertNotEqual(pairs.exercise("pooled", self.next_seed()), pairs.exercise("pooled", 0))

    def test_change(self):
        self.log((False, False), 3)
        self.assertFalse(pairs.changed(pairs.records(self.db, self.day)))
        self.log((True, False), 2)
        self.assertEqual(pairs.changed(pairs.records(self.db, self.day)), {"pooled": 0})
        self.log((True, True))
        self.assertFalse(pairs.changed(pairs.records(self.db, self.day)))

    def tasks(self, **kw):
        from kit.exam.cross import Plan, candidates
        return [p.q for p in candidates(self.db, self.day, Plan(**kw)) if isinstance(p.q, pairs.Task)]

    def test_integrated(self):
        self.assertFalse(self.tasks(minutes=2))
        self.assertFalse(self.tasks(mode="review"))
        self.assertIn(pairs.Task("pooled", 0), self.tasks())
        pairs.open_case(self.db, "pooled", 0)
        self.assertNotIn(pairs.Task("pooled", 0), self.tasks(mode="new"))
        self.log((False, True), age=1)
        self.assertEqual(self.tasks(mode="review"), [pairs.Task("pooled", 0)])
        self.assertNotIn(pairs.Task("pooled", 0), self.tasks(mode="new"))

    def test_support(self):
        from kit.exam import cross, question
        from kit.history import record
        q = question("v-x-unbiased-1")
        record(self.db, q, False, day=self.day)
        def rank():
            return next(p.rank for p in cross.candidates(self.db, self.day)
                        if p.q == pairs.Task("pooled", 0))
        self.assertEqual(rank(), 2)
        record(self.db, q, True, day=self.day)
        self.assertEqual(rank(), 4)

    def test_return(self):
        from kit.exam.cross import related, Plan
        p = related(self.db, self.day, Plan(), "pooled")
        self.assertEqual(p.group, "unbiased")
        self.assertNotIsInstance(p.q, pairs.Task)
        self.assertIsNone(related(self.db, self.day, None, "pooled"))

    def test_stats(self):
        self.log((True, False), 1)
        self.log((True, True))
        self.log((True, True), seed=1)
        self.assertEqual(pairs.first_pass(pairs.records(self.db, self.day)), {"prob": [2, 1, 1]})

    def test_manual_budget(self):
        from kit.exam import pair_ui
        from kit.exam.cross import Plan
        app = Mock()
        with self.assertRaises(ValueError):
            pair_ui.start(app, "pooled", 0, Plan(2))
        app.screen.assert_not_called()
        self.assertFalse(pairs.seen(self.db))

    def test_alternation_after_pair(self):
        from kit.exam import cross
        from kit.bank import lookup
        from kit.history import record
        plan = cross.Plan(alternate=True)
        self.log((True, True))
        self.assertFalse(any(p.q.subject == "prob" for p in cross.candidates(self.db, self.day, plan)))
        record(self.db, lookup("oral1"), True, day=self.day)
        opts = cross.candidates(self.db, self.day, plan)
        self.assertIn("prob", {p.q.subject for p in opts})
        self.assertNotIn("oral", {p.q.subject for p in opts})

    def test_opened_oral_is_not_new(self):
        from kit.exam import cross, rounds
        from kit.bank import lookup
        run = rounds.Run(self.db, cross.Plan(), cross.Option(lookup("oral1"), "口述", 4))
        self.assertNotIn("oral1", {p.q.id for p in cross.candidates(self.db, self.day)})
        rounds.cancel(self.db, run.number)
        self.assertNotIn("oral1", {p.q.id for p in cross.candidates(
            self.db, self.day, cross.Plan(mode="new"))})

    def test_checksum_answers(self):
        self.check("checksum", (10, 18))

    def test_lower_answers(self):
        self.check("lower", (5, 12))

    def test_evict_answers(self):
        self.check("evict", (7, 5))

    def test_window_answers(self):
        self.check("window", (12, 10))

    def test_freq_answers(self):
        self.check("freq", (13, 5))

    def test_mutable_answers(self):
        self.check("mutable", (12, 5))

    def test_range_answers(self):
        self.check("range", (10, 2))

    def test_stack_answers(self):
        self.check("stack", (5, 8))

    def test_jump_answers(self):
        self.check("jump", (21, 5))

    def test_forbidden_landings(self):
        from random import Random
        for seed in range(20):
            r = Random(seed)
            n = r.randint(2, 6)+2
            k = r.randint(2, n-1)
            counts = [1, 1]
            for i in range(2, n+1):
                counts.append(0 if i == k else counts[-1]+counts[-2])
            self.assertEqual(pairs.exercise("jump", seed).second.answer, counts[n])

    def test_relax_answers(self):
        self.check("relax", (11, 12))

    def test_component_answers(self):
        self.check("component", (4, 11))

    def test_heap_order_changes(self):
        from heapq import heapify, heappop, heappush
        from random import Random
        for seed in range(256):
            rng = Random(seed)
            a, b, c = rng.randint(2, 6), rng.randint(2, 6)+2, rng.randint(2, 6)+1
            heap = [a+b, a, a+b+c, a+c]
            heapify(heap)
            low = heappop(heap)
            heappush(heap, c)
            self.check("priority", (low, heap[0]), seed)

    def test_priority_answers(self):
        self.check("priority", (5, 3))

    def test_cover_answers(self):
        self.check("cover", (3, 2))

    def test_rotate_answers(self):
        self.check("rotate", (19, 26))

    def test_prefix_answers(self):
        self.check("prefix", (4, 1))

    def test_matrix_answers(self):
        self.check("matrix", (10, 16))

    def test_retained_answers(self):
        self.check("retained", (65, 62))

    def test_relative_answers(self):
        self.check("relative", (10, 20))

    def test_deadline_answers(self):
        self.check("deadline", (9, 11))

    def test_median_answers(self):
        self.check("median", (13, 5))

    def test_baseline_answers(self):
        self.check("baseline", (7, 4))

    def test_balance_answers(self):
        self.check("balance", (35, 30))

    def test_negative_answers(self):
        self.check("negative", (32, 35))

    def test_scale_answers(self):
        self.check("scale", (1250, Fraction(25, 4)))

    def test_office_answers(self):
        self.check("office", (21, 0))

    def test_weight_answers(self):
        self.check("weight", (74, 80))

    def test_interval_answers(self):
        self.check("interval", (10, 7))

    def test_survey_answers(self):
        self.check("survey", (5, 3))

    def test_budget_answers(self):
        self.check("budget", (700, 180))

    def test_repeat_answers(self):
        self.check("repeat", (35, 96))

    def test_threshold_answers(self):
        self.check("threshold", (12, 7))

    def test_split_answers(self):
        self.check("split", (35, 21))

    def test_rank_answers(self):
        self.check("rank", (1, 2))

    def test_basis_answers(self):
        self.check("basis", (5, 7))

    def test_slope_answers(self):
        self.check("slope", (20, 17))

    def test_area_answers(self):
        self.check("area", (12, 37))

    def test_conditional_answers(self):
        self.check("conditional", (Fraction(37, 72), Fraction(31, 66)))

    def test_test_answers(self):
        self.check("test", (Fraction(7, 10), Fraction(7, 12)))

    def test_complete_answers(self):
        self.check("complete", (21, 15))

    def test_arrange_answers(self):
        self.check("arrange", (42, 21))

    def test_speed_answers(self):
        self.check("speed", (12, Fraction(11, 6)))

    def test_block_answers(self):
        self.check("block", (6, 249))

    def test_flow_answers(self):
        self.check("flow", (8, 10))

    def test_merge_answers(self):
        self.check("merge", (5, 11))

    def test_backup_answers(self):
        self.check("backup", (35, 0))

    def test_parallel_answers(self):
        self.check("parallel", (Fraction(17, 20), Fraction(7, 20)))

    def test_decision_answers(self):
        self.check("decision", (1, 2))

    def test_capacity_answers(self):
        self.check("capacity", (15, Fraction(15, 7)))
