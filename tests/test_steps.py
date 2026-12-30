from fractions import Fraction as F

from kit.db import connect
from kit.exam import Step, TOPICS, worked
from kit.exam.lessons import check, steps
from kit.history import history
from tests.base import Case


class Steps(Case):
    def test_fraction(self):
        step = Step("確率", F(1, 2), "分母を確かめる")
        self.assertTrue(check(step, "０．５"))
        self.assertFalse(check(step, "2/3"))
        for bad in ("", "1/0", "one", "1+2"):
            with self.assertRaises(ValueError):
                check(step, bad)

    def test_all_topics(self):
        for key in TOPICS:
            for seed in (0, 1, 7, 12, 70, 999999999):
                qid = f"v-x-{key}-{seed}"
                for task in steps(qid):
                    self.assertTrue(task.prompt and task.method)
                    self.assertTrue(check(task, str(task.answer)))
                    self.assertFalse(check(task, str(task.answer + 1)))

    def test_step_resume(self):
        from kit.exam.lessons import progress, submit_step, unfinished
        qid = "v-x-project-9"
        with connect() as db:
            self.assertFalse(submit_step(db, qid, 0, "-999"))
            self.assertEqual(unfinished(db), [qid])
        with connect() as db:
            self.assertEqual(progress(db, qid), (0, 1))
            for i, step in enumerate(steps(qid)):
                self.assertTrue(submit_step(db, qid, i, str(step.answer)))
                with self.assertRaises(ValueError):
                    submit_step(db, qid, i, str(step.answer))
            self.assertFalse(unfinished(db))
            self.assertFalse(history(db))

    def test_transfer(self):
        from datetime import date
        from kit.exam.lessons import submit_step, transfer
        from kit.commands.budget import set_time
        qid = "v-x-onto-2"
        with connect() as db:
            self.assertIsNone(transfer(db, qid, date.today()))
            for i, step in enumerate(steps(qid)):
                submit_step(db, qid, i, str(step.answer))
            self.assertIsNone(transfer(db, qid, date.today(), 1))
            other = transfer(db, qid, date.today())
            self.assertNotEqual(worked(other.qid).prompt, worked(qid).prompt)
            set_time(db, 0)
            self.assertIsNone(transfer(db, qid, date.today()))
            self.assertFalse(history(db))

    def test_project(self):
        pair = steps("v-x-project-0")
        self.assertEqual(tuple(step.answer for step in pair), (65, 65))

    def test_solve(self):
        pair = steps("v-x-solve-0")
        self.assertEqual(tuple(step.answer for step in pair), (28, -9))

    def test_power(self):
        pair = steps("v-x-power-0")
        self.assertEqual(tuple(step.answer for step in pair), (9, 1))

    def test_integral(self):
        pair = steps("v-x-integral-0")
        self.assertEqual(tuple(step.answer for step in pair), (4, 20))

    def test_minimum(self):
        pair = steps("v-x-minimum-0")
        self.assertEqual(tuple(step.answer for step in pair), (39, 35))

    def test_series(self):
        pair = steps("v-x-series-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(2, 9), F(7, 2)))

    def test_bayes(self):
        pair = steps("v-x-bayes-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(14, 100), F(602, 10000)))

    def test_sampling(self):
        pair = steps("v-x-sampling-0")
        self.assertEqual(tuple(step.answer for step in pair), (91, 49))

    def test_variance(self):
        pair = steps("v-x-variance-0")
        self.assertEqual(tuple(step.answer for step in pair), (225, 12))

    def test_multiples(self):
        pair = steps("v-x-multiples-0")
        self.assertEqual(tuple(step.answer for step in pair), (72, 1))

    def test_onto(self):
        pair = steps("v-x-onto-0")
        self.assertEqual(tuple(step.answer for step in pair), (19683, 512))

    def test_leaves(self):
        pair = steps("v-x-leaves-0")
        self.assertEqual(tuple(step.answer for step in pair), (15, 39))

    def test_calls(self):
        pair = steps("v-x-calls-0")
        self.assertEqual(tuple(step.answer for step in pair), (109, 67))

    def test_loops(self):
        pair = steps("v-x-loops-0")
        self.assertEqual(tuple(step.answer for step in pair), (12, 3))

    def test_alias(self):
        pair = steps("v-x-alias-0")
        self.assertEqual(tuple(step.answer for step in pair), (8, 7))

    def test_shortest(self):
        pair = steps("v-x-shortest-0")
        self.assertEqual(tuple(step.answer for step in pair), (7, 16))

    def test_lis(self):
        pair = steps("v-x-lis-0")
        self.assertEqual(tuple(step.answer for step in pair), (2, 1))

    def test_intervals(self):
        pair = steps("v-x-intervals-0")
        self.assertEqual(tuple(step.answer for step in pair), (8, 17))

    def test_cache(self):
        pair = steps("v-x-cache-0")
        self.assertEqual(tuple(step.answer for step in pair), (2, 4))

    def test_lru(self):
        pair = steps("v-x-lru-0")
        self.assertEqual(tuple(step.answer for step in pair), (1, 1))

    def test_fcfs(self):
        pair = steps("v-x-fcfs-0")
        self.assertEqual(tuple(step.answer for step in pair), (4, 1))

    def test_loss(self):
        pair = steps("v-x-loss-0")
        self.assertEqual(tuple(step.answer for step in pair), (48, 54))

    def test_recovery(self):
        pair = steps("v-x-recovery-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(21, 5), F(3, 10)))

    def test_redundancy(self):
        pair = steps("v-x-redundancy-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(36, 125), F(8, 125)))

    def test_singular(self):
        pair = steps("v-x-singular-0")
        self.assertEqual(tuple(step.answer for step in pair), (8, -22))

    def test_orthogonal(self):
        pair = steps("v-x-orthogonal-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(17, 65), F(119, 65)))

    def test_fit(self):
        pair = steps("v-x-fit-0")
        self.assertEqual(tuple(step.answer for step in pair), (14, 34))

    def test_chain(self):
        pair = steps("v-x-chain-0")
        self.assertEqual(tuple(step.answer for step in pair), (25, 50))

    def test_triangle(self):
        pair = steps("v-x-triangle-0")
        self.assertEqual(tuple(step.answer for step in pair), (2, F(32, 3)))

    def test_taylor(self):
        pair = steps("v-x-taylor-0")
        self.assertEqual(tuple(step.answer for step in pair), (32768, 120))

    def test_waiting(self):
        pair = steps("v-x-waiting-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(3, 16), F(3, 13)))

    def test_stationary(self):
        pair = steps("v-x-stationary-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(3, 10), F(9, 7)))

    def test_unbiased(self):
        pair = steps("v-x-unbiased-0")
        self.assertEqual(tuple(step.answer for step in pair), (F(13, 2), 75))

    def test_spacing(self):
        pair = steps("v-x-spacing-0")
        self.assertEqual(tuple(step.answer for step in pair), (4, 9))

    def test_cycles(self):
        pair = steps("v-x-cycles-0")
        self.assertEqual(tuple(step.answer for step in pair), (28, 28))

    def test_bounded(self):
        pair = steps("v-x-bounded-0")
        self.assertEqual(tuple(step.answer for step in pair), (190, 15))

    def test_unwind(self):
        pair = steps("v-x-unwind-0")
        self.assertEqual(tuple(step.answer for step in pair), (4, 14))

    def test_queue(self):
        pair = steps("v-x-queue-0")
        self.assertEqual(tuple(step.answer for step in pair), (11, 1))

    def test_slice(self):
        pair = steps("v-x-slice-0")
        self.assertEqual(tuple(step.answer for step in pair), (1, 3))

    def test_spanning(self):
        pair = steps("v-x-spanning-0")
        self.assertEqual(tuple(step.answer for step in pair), (1, 8))

    def test_coins(self):
        pair = steps("v-x-coins-0")
        self.assertEqual(tuple(step.answer for step in pair), (8, 80))

    def test_lcs(self):
        pair = steps("v-x-lcs-0")
        self.assertEqual(tuple(step.answer for step in pair), (2, 4))

    def test_offset(self):
        pair = steps("v-x-offset-0")
        self.assertEqual(tuple(step.answer for step in pair), (8, 8192))

    def test_pipeline(self):
        pair = steps("v-x-pipeline-0")
        self.assertEqual(tuple(step.answer for step in pair), (6, 23))

    def test_signed(self):
        pair = steps("v-x-signed-0")
        self.assertEqual(tuple(step.answer for step in pair), (235, 256))

    def test_availability(self):
        pair = steps("v-x-availability-0")
        self.assertEqual(tuple(step.answer for step in pair), (77, F(13, 77)))

    def test_net(self):
        pair = steps("v-x-net-0")
        self.assertEqual(tuple(step.answer for step in pair), (84, 93))

    def test_failover(self):
        pair = steps("v-x-failover-0")
        self.assertEqual(tuple(step.answer for step in pair), (23, 11))
