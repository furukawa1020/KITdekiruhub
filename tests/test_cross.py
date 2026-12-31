from datetime import date, timedelta
from unittest.mock import Mock, patch

from kit.bank import lookup
from kit.commands.profiles import apply, TRACKS
from kit.db import connect
from kit.exam import cross
from kit.history import history, record
from tests.base import Case


class Cross(Case):
    day = date.today()
    old = day - timedelta(days=1)

    def setUp(self):
        super().setUp()
        self.db = self.enterContext(connect())

    def options(self, **kw):
        return cross.candidates(self.db, self.day, cross.Plan(**kw))

    def subjects(self, **kw):
        return {p.q.subject for p in self.options(**kw)}

    def test_mix(self):
        self.assertTrue({"linear", "english", "risk"} <= self.subjects())
        self.assertTrue(all(p.why and p.title for p in self.options()))
        self.assertFalse(history(self.db))

    def test_code(self):
        from kit.commands.codebook import CASES
        self.assertNotIn("code", {p.q.subject for p in self.options(minutes=4)
                                  if not isinstance(p.q, cross.pairs.Task)})
        ids = [p.q.id for p in self.options() if p.q.subject == "code" and not isinstance(p.q, cross.pairs.Task)]
        self.assertTrue(ids and set(ids) <= CASES.keys())

    def test_oral(self):
        prompts = {p.why for p in self.options() if p.q.subject == "oral"}
        self.assertEqual(len(prompts), 2)
        self.assertTrue(all("自己評価" in why for why in prompts))

    def test_eligibility(self):
        from kit.commands.targets import paused, save
        apply(self.db, "risk")
        self.assertEqual(self.subjects(), {"oral", "english", "risk"})
        save(self.db, TRACKS["risk"][0], str(self.old))
        self.assertFalse(self.options())
        apply(self.db, "tokyo")
        paused(self.db)
        self.db.execute("INSERT INTO paused VALUES(?)", (TRACKS["tokyo"][0],))
        self.assertFalse(self.options())

    def test_load(self):
        first = self.options()[0].q
        record(self.db, first, True, seconds=60, day=self.day-timedelta(days=6))
        self.assertNotEqual(self.options()[0].q.subject, first.subject)
        record(self.db, first, False, day=self.day+timedelta(days=1))
        self.assertNotIn(first.id, [p.q.id for p in self.options() if p.rank == 0])

    def test_review(self):
        q = lookup("warm2")
        record(self.db, q, False, day=self.old)
        self.assertEqual(self.options()[0].q, q)
        record(self.db, q, True, day=self.day)
        self.assertNotIn(q, [p.q for p in self.options()])

    def test_interview(self):
        from kit.exam.interview import rows
        rows(self.db)
        self.db.execute("INSERT INTO interview_log VALUES(NULL,?,?,?,?,?,?,?,?)",
                        (str(self.old), "research", "oral1", 1, 0, 1, 2, 3))
        self.assertEqual(self.options()[0].q.id, "oral1")
        record(self.db, lookup("oral1"), True, day=self.day)
        self.assertNotIn("oral1", {p.q.id for p in self.options()})

    def test_paper(self):
        from kit.exam.papers import save
        save(self.db, "A", "24", "1", 3, 10, day=self.old, subject="algo")
        self.assertEqual(self.options()[0].q.subject, "algo")
        save(self.db, "A", "24", "1", 10, 10, day=self.day, subject="algo")
        self.assertFalse(any("50％" in p.why for p in self.options()))

    def test_school(self):
        for p in ("risk", "tokyo"):
            apply(self.db, p)
        self.assertNotIn("risk", self.subjects(school=TRACKS["tokyo"][0]))
        self.assertNotIn("code", self.subjects(school=TRACKS["risk"][0]))
        self.assertIn("code", self.subjects())
        self.assertFalse(self.options(school="A"))

    def test_quiet(self):
        from kit.training.listening import transcript
        self.assertFalse(any(transcript(p.q) or p.q.subject in ("oral", "code")
                             for p in self.options(quiet=True)))

    def test_review_only(self):
        self.assertFalse(self.options(mode="review"))
        q = lookup("oral2")
        record(self.db, q, False, day=self.old)
        self.assertEqual([p.q for p in self.options(mode="review")], [q])

    def test_no_seen(self):
        from kit.training.exposure import opened
        q = lookup("warm2")
        opened(self.db, q, self.old)
        self.assertNotIn(q, [p.q for p in self.options(mode="new")])

    def test_time(self):
        from kit.commands.budget import set_time
        self.assertEqual(cross.duration(" １２ "), 12)
        for val in ("-5", "0", "1441", "1.2"):
            with self.assertRaises(ValueError):
                cross.duration(val)
        set_time(self.db, 3)
        self.assertTrue(all(p.q.mins <= 3 for p in self.options()))
        set_time(self.db, 0)
        self.assertFalse(self.options())

    def test_light(self):
        opts = self.options(light=True)
        self.assertTrue(opts and all(p.q.mins <= 3 and p.q.level <= 2 for p in opts))

    def test_alternate(self):
        record(self.db, lookup("oral1"), False, day=self.day)
        self.assertNotIn("oral", self.subjects(alternate=True))
        self.assertIn("oral", self.subjects())

    def test_alternatives(self):
        opts = self.options()
        result = cross.shortlist(opts)
        self.assertEqual(result[0], opts[0])
        self.assertEqual(len({p.q.subject for p in result}), 3)
        self.assertFalse(cross.shortlist([]))

    def test_skip(self):
        key = self.options()[0].q.id
        self.assertNotIn(key, {p.q.id for p in self.options(skip=(key,))})
        self.assertEqual(self.options()[0].q.id, key)
        self.assertFalse(history(self.db))

    def test_preferences(self):
        self.assertEqual(cross.defaults(self.db), cross.Plan())
        cross.defaults(self.db, cross.Plan(7, quiet=True, mode="new", skip=("a",)))
        self.assertEqual(cross.defaults(self.db), cross.Plan(7, quiet=True, mode="new"))
        self.assertEqual(cross.defaults(self.db, cross.Plan()), cross.Plan())

    def test_stale(self):
        from kit.exam import tutor
        from kit.commands.budget import set_time
        app = Mock()
        item = self.options()[0]
        set_time(self.db, 0)
        self.db.commit()
        with patch.object(tutor, "show") as show:
            tutor.start(app, self.day, cross.Plan(), item)
            show.assert_called_once()
            app.single.assert_not_called()

    def begin(self, key="warm2", minutes=15):
        from kit.exam.rounds import Run
        run = Run(self.db, cross.Plan(minutes=minutes), cross.Option(lookup(key), "test", 0))
        run.advance(self.db)
        return run

    def test_track(self):
        run = self.begin()
        run.finish(self.db, run.problem.answers[0])
        self.assertEqual(self.db.execute("SELECT attempt FROM cross_run").fetchone()[0],
                         history(self.db)[0]["id"])

    def test_remaining(self):
        run = self.begin()
        run.finish(self.db, rating=False)
        self.assertEqual(run.remaining_plan().minutes, 15-run.problem.mins)
        run.elapsed = 240.1
        self.assertEqual(run.remaining_plan().minutes, 10)
        run.elapsed = 900
        self.assertIsNone(run.remaining_plan())

    def test_restore(self):
        from kit.exam.rounds import pending, resume
        run = self.begin(minutes=9)
        self.assertFalse(pending(self.db, self.old))
        again = resume(self.db, run.number)
        self.assertEqual(again.plan, run.plan)
        self.assertEqual(again.advance(self.db), run.problem)
        self.assertEqual(len(pending(self.db, self.day)), 1)

    def test_hints(self):
        from kit.exam.rounds import resume
        run = self.begin()
        run.mark_hint(self.db)
        again = resume(self.db, run.number)
        again.advance(self.db)
        again.finish(self.db, rating=True)
        self.assertEqual(again.passed, 0)
        self.assertTrue(history(self.db)[0]["helped"])

    def test_once(self):
        from kit.exam.rounds import resume
        run = self.begin()
        other = resume(self.db, run.number)
        other.advance(self.db)
        run.finish(self.db, rating=True)
        with self.assertRaises(ValueError):
            other.finish(self.db, rating=False)
        self.assertEqual(len(history(self.db)), 1)

    def test_cancel(self):
        from kit.exam.rounds import cancel, pending
        run = self.begin()
        run.finish(self.db, rating=True)
        cancel(self.db, run.number)
        new = self.begin("oral1")
        cancel(self.db, new.number)
        self.assertFalse(pending(self.db, self.day))
        with self.assertRaises(ValueError):
            new.finish(self.db, rating=True)
        self.assertEqual(len(history(self.db)), 1)

    def test_counts(self):
        from kit.exam.rounds import counts
        self.begin("oral1").finish(self.db, rating=True)
        self.begin().finish(self.db, rating=False)
        s = self.begin()
        s.confidence = "勘"
        s.finish(self.db, rating=True)
        record(self.db, lookup("oral2"), True)
        self.assertEqual(counts(self.db, self.day), {"自己評価": 1, "失点": 1, "勘で正解": 1})

    def test_distinct_days(self):
        from kit.exam.rounds import weak
        for age in (0, 0, 13, 14):
            run = self.begin()
            run.finish(self.db, rating=False)
            self.db.execute("UPDATE attempts SET day=? WHERE id=?",
                            (str(self.day-timedelta(days=age)), run.attempt))
        self.assertEqual(weak(self.db, self.day), [("grammar", "文法", 2)])

    def test_focus(self):
        for key in ("grammar", "stack", "integral"):
            self.assertEqual({p.group for p in self.options(focus=key)}, {key})

    def test_language(self):
        self.assertEqual(cross.interpret("総合おまかせ１５分"), cross.Plan())
        self.assertIsNone(cross.interpret("英語を5分"))
        self.assertEqual(cross.interpret("総合で復習 交互 8分"),
                         cross.Plan(8, mode="review", alternate=True))
        with self.assertRaises(ValueError):
            cross.interpret("総合で-3分")

    def test_notifications(self):
        from kit.reminders import integrated, claim, configure
        from datetime import datetime, time
        now = datetime.combine(self.day, time(19, 30))
        integrated(self.db, True)
        configure(self.db, True, "19:00")
        cross.pilot.rest(self.db, self.day, True)
        self.assertFalse(claim(self.db, now))
        cross.pilot.rest(self.db, self.day, False)
        self.assertTrue(claim(self.db, now))
        self.assertFalse(claim(self.db, now))

    def test_popup(self):
        from kit.alerts import Alerts
        popup = Mock(exam_mode=False, cross_mode=True)
        with patch("kit.exam.tutor.show") as show:
            popup.app.busy = True
            Alerts.start(popup)
            show.assert_not_called()
            popup.app.busy = False
            Alerts.start(popup)
            show.assert_called_once_with(popup.app)
