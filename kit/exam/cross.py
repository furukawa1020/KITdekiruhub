"""Select one cross-subject activity at a time from on-device evidence."""
from dataclasses import dataclass
from datetime import timedelta

from kit.bank import Question, bank
from kit.commands.codebook import CASES
from kit.commands.review import schedule
from kit.history import history, independent
from kit.training.skills import skill, name
from . import TOPICS, parse, question, pilot
from . import pairs


@dataclass(frozen=True)
class Plan:
    minutes: int = 15
    school: str = ""
    quiet: bool = False
    mode: str = "auto"
    light: bool = False
    alternate: bool = False
    skip: tuple = ()
    focus: str = ""
    last_subject: str = ""

    def __post_init__(self):
        pilot.Goal(self.minutes, kind=self.mode)


def duration(text):
    value = text.strip()
    if not value.isdecimal() or len(value) > 4:
        raise ValueError("空き時間は1〜1440分で指定してください。")
    return Plan(minutes=int(value)).minutes


@dataclass(frozen=True)
class Option:
    q: Question | pairs.Task
    why: str
    rank: int

    @property
    def group(self):
        if isinstance(self.q, pairs.Task):
            return pairs.TOPICS[self.q.key].group
        if self.q.id.startswith("v-x-"):
            return parse(self.q.id)[0]
        return skill(self.q.id, self.q.subject)

    @property
    def title(self):
        if isinstance(self.q, pairs.Task):
            return pairs.TOPICS[self.q.key].title
        if self.group in TOPICS:
            return TOPICS[self.group].title
        return name(self.group)


def schools(db, day):
    from kit.commands.targets import active
    return [r["name"] for r in active(db) if not r["exam"] or r["exam"] >= str(day)]


def weights(db, day, plan):
    from kit.commands.targets import active, targets
    from kit.priority import priority
    if plan.school:
        from kit.commands.subjects import SUBJECTS, weights as allocation
        if plan.school not in schools(db, day):
            return {}
        data = allocation(db, plan.school) or dict.fromkeys(SUBJECTS, 1)
        return {k: v/sum(data.values()) for k, v in data.items()}
    if targets(db) and not active(db):
        return {}
    return priority(db, day)


def interview_misses(db, rows, day):
    from .interview import rows as interviews
    latest = {r["qid"]: r for r in interviews(db) if r["day"] <= str(day)}
    done = {r["qid"]: r["day"] for r in rows}
    return {k for k, r in latest.items()
            if r["day"] < str(day) and not (r["passed"] and r["follow"])
            and done.get(k, "") <= r["day"]}


def candidates(db, day, plan=Plan()):
    limit = pilot.available(db, day, pilot.Goal(plan.minutes))
    if not limit or pilot.rest(db, day):
        return []
    rows = [r for r in history(db) if r["day"] <= str(day)]
    dates = schedule(rows)
    items = bank()
    from kit.training.priority import review_queue
    urgent = review_queue(db, rows, day, items)
    oral = interview_misses(db, rows, day)
    choices = []
    for q in items.values():
        if q.mins <= limit and q.id in urgent:
            choices.append(Option(q, urgent[q.id], 0))
            continue
        if q.mins <= limit and q.id in oral and q.subject == "oral":
            choices.append(Option(q, "面接で説明が残った問いを再び自己評価", 1))
            continue
        if q.mins > limit or dates.get(q.id, day) > day:
            continue
        if q.subject == "english" and q.answers[0] != "@self":
            choices.append(Option(q, "英語の復習" if q.id in dates else "新しい英文", 4))
        if q.id in CASES:
            choices.append(Option(q, "Pythonで実装してテストに提出", 4))
        if q.subject == "oral" and q.answers[0] == "@self":
            from .interview import TRACKS
            track = "リスク口述" if q.id in TRACKS["risk"][1] else "研究口述"
            choices.append(Option(q, track + "を声に出して自己評価", 4))
    from . import papers
    gaps = {r["subject"] for r in papers.due(papers.records(db), day)
            if 2*r["score"] < r["maximum"] and (not plan.school or plan.school == r["school"])}
    for pick in pilot.plan(db, day, pilot.Goal(limit, kind=plan.mode), pool=True):
        q = question(pick.qid)
        if q.subject in gaps:
            choices.append(Option(q, "復習期日の過去問で50％未満の科目　" + pick.reason, 1))
        else:
            choices.append(Option(q, pick.reason, 2 if q.id in dates else 4))

    shares = weights(db, day, plan)
    choices = [p for p in choices if shares.get(p.q.subject)]

    from .rounds import pending
    unfinished = {r["qid"] for r in pending(db, day)}
    choices = [p for p in choices if p.q.id not in unfinished]
    if plan.mode == "review":
        choices = [p for p in choices if p.q.id in dates or p.q.id in oral]
    if plan.mode == "new":
        from kit.training.exposure import displays
        seen = {k for k, r in displays(db).items() if r["opened"] <= str(day)}
        seen.update(row[0] for row in db.execute("SELECT qid FROM cross_run WHERE day<=?", (str(day),)))
        seen.update(row[0] for row in db.execute("SELECT qid FROM cross_views WHERE day<=?", (str(day),)))
        seen.update(r["qid"] for r in rows)
        from .interview import rows as log
        seen.update(r["qid"] for r in log(db) if r["day"] <= str(day))
        choices = [p for p in choices if p.q.id not in seen]
    pair_rows = pairs.records(db, day)
    needs = struggling(rows, day)
    for p in pairs.suggest(db, day, plan, pair_rows, limit):
        if shares.get(p.q.subject):
            if p.group in needs and p.rank == 4:
                p = Option(p.q, "直近の失点を二段階で確認", 2)
            choices.append(p)
    if plan.light:
        choices = [p for p in choices if p.q.mins <= 3 and p.q.level <= 2]
    if plan.quiet:
        from kit.training.listening import transcript
        choices = [p for p in choices if p.q.subject not in ("oral", "code") and not transcript(p.q)]
    from collections import Counter
    used = Counter()
    for r in rows:
        if r["day"] >= str(day-timedelta(days=6)):
            used[r["subject"]] += max(1, (r["seconds"]+59)//60)

    for r in pair_rows:
        if r["day"] >= str(day-timedelta(days=6)) and r["topic"] in pairs.TOPICS:
            used[pairs.TOPICS[r["topic"]].subject] += max(1, (r["seconds"]+59)//60)
    choices = [p for p in choices if p.q.id not in plan.skip]
    if plan.focus:
        choices = [p for p in choices if p.group == plan.focus]
    last = plan.last_subject or (rows[-1]["subject"] if rows and rows[-1]["day"] == str(day) else "")
    if plan.alternate and not plan.last_subject and pair_rows and pair_rows[-1]["day"] == str(day):
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='pair_anchor'").fetchone():
            anchor = db.execute("SELECT attempt FROM pair_anchor WHERE id=?",
                                (pair_rows[-1]["id"],)).fetchone()
            if anchor and (not rows or rows[-1]["id"] <= anchor[0]):
                last = pairs.TOPICS[pair_rows[-1]["topic"]].subject
    if plan.alternate and last:
        choices = [p for p in choices if p.q.subject != last] or choices

    def order(item):
        return item.rank, (used[item.q.subject]+1)/shares[item.q.subject], item.q.level, item.q.mins

    return sorted(choices, key=order)


def shortlist(options):
    result = {}
    for item in options:
        result.setdefault(item.q.subject, item)
        if len(result) == 3:
            break
    return list(result.values())


def defaults(db, save=None):
    from dataclasses import asdict
    import json
    db.execute("CREATE TABLE IF NOT EXISTS cross_settings(id INTEGER PRIMARY KEY, data TEXT)")
    if save is not None:
        data = asdict(save)
        data.pop("skip")
        data.pop("focus")
        data.pop("last_subject")
        db.execute("INSERT OR REPLACE INTO cross_settings VALUES(1,?)", (json.dumps(data),))
    row = db.execute("SELECT data FROM cross_settings WHERE id=1").fetchone()
    return Plan(**json.loads(row[0])) if row else Plan()


def interpret(message, base=Plan()):
    import re
    from dataclasses import replace
    from kit.grading import normalize
    text = normalize(message)
    if "総合" not in text:
        return None
    match = re.search(r"([+-]?[0-9.]+) *分", text)
    mode = ("review" if "復習" in text else "new" if "初見" in text else
            "auto" if "おまかせ" in text else base.mode)
    return replace(base, minutes=duration(match[1]) if match else base.minutes, mode=mode,
                   light=base.light or "軽" in text, quiet=base.quiet or "静か" in text,
                   alternate=base.alternate or "交互" in text)


def struggling(rows, day):
    """Latest attempt per skill, limited to the last two weeks."""
    last = {}
    for r in rows:
        if r["day"] < str(day-timedelta(days=13)):
            continue
        key = r["qid"]
        if key.startswith("v-x-"):
            group = parse(key)[0]
        elif r["subject"] in ("code", "english"):
            group = skill(key, r["subject"])
        else:
            continue
        last[group] = not independent(r)
    return {key for key, missed in last.items() if missed}


def related(db, day, plan, key):
    from dataclasses import replace
    if plan is None:
        return None
    focused = replace(plan, focus=pairs.TOPICS[key].group, alternate=False)
    return next((p for p in candidates(db, day, focused) if not isinstance(p.q, pairs.Task)), None)
