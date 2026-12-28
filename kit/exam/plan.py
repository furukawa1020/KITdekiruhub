"""Select one problem per topic using active targets and observed attempts."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
import re

from kit.commands.review import schedule
from kit.commands.targets import active, paused, targets
from kit.grading import normalize
from kit.history import history, independent
from kit.priority import priority
from . import TOPICS, parse, question, worked


def fresh(key, rows):
    """Different seeds may yield identical text. Exclude the entire seen prompt."""
    prefix = f"v-x-{key}-"
    used = {r["qid"] for r in rows if r["qid"].startswith(prefix)}
    prompts = {worked(qid).prompt for qid in used}
    # Bound the search even for finite families such as recursive call counts.
    start = len(used)
    for seed in range(start, start+128):
        qid = prefix + str(seed)
        if qid not in used and worked(qid).prompt not in prompts:
            return question(qid)
    return None


@dataclass(frozen=True)
class Pick:
    qid: str
    reason: str

    @property
    def topic(self):
        return TOPICS[parse(self.qid)[0]]


@dataclass
class Report:
    first: int = 0
    passed: int = 0
    recovered: int = 0
    unresolved: int = 0
    transfers: int = 0
    succeeded: int = 0
    due: date | None = None


def attempts(rows, day):
    return [r for r in rows if r["day"] <= str(day) and r["qid"].startswith("v-x-")]


def report(rows, day):
    """Count distinct prompts. One difficulty can trigger one later transfer."""
    rows = attempts(rows, day)
    dates = schedule(rows)
    result = {key: Report() for key in TOPICS}
    seen, pending, recovered, transfer = set(), {}, set(), {}
    for row in rows:
        qid, stamp = row["qid"], row["day"]
        key, _ = parse(qid)
        summary = result[key]
        identity = (key, worked(qid).prompt)
        passed = independent(row)
        if identity not in seen:
            summary.first += 1
            summary.passed += int(passed)
            seen.add(identity)
            if key in transfer and transfer[key] < stamp:
                summary.transfers += 1
                summary.succeeded += int(passed)
                del transfer[key]
        if not passed:
            pending[identity] = stamp
            transfer.setdefault(key, stamp)
        elif identity in pending and pending[identity] < stamp:
            del pending[identity]
            if identity not in recovered:
                recovered.add(identity)
                summary.recovered += 1
        summary.due = min(summary.due or dates[qid], dates[qid])
    for key, _ in pending:
        result[key].unresolved += 1
    return result


def propose(db, day, budget):
    if budget not in (5, 10, 20):
        raise ValueError("5分・10分・20分のいずれかを選んでください。")
    if not active(db) and (targets(db) or paused(db)):
        return []
    weights = priority(db, day)
    rows = attempts(history(db), day)
    dates = schedule(rows)
    stats = report(rows, day)
    latest = {r["qid"]: r for r in rows}
    by_key = defaultdict(list)
    for qid, due in dates.items():
        if due <= day:
            by_key[parse(qid)[0]].append(qid)

    done = Counter()
    today = set()
    for r in rows:
        if r["day"] == str(day):
            today.add(parse(r["qid"])[0])
            done[r["subject"]] += question(r["qid"]).mins

    candidates = {}
    for key, topic in TOPICS.items():
        if not weights.get(topic.subject) or key in today:
            continue
        if by_key[key]:
            def order(qid):
                return independent(latest[qid]), dates[qid], qid

            qid = min(by_key[key], key=order)
            row = latest[qid]
            why = "前回の誤答" if not row["ok"] else "支援ありで正解" if row["helped"] else "定期復習"
            rank = 0 if not independent(row) or stats[key].unresolved else 1
            item = Pick(qid, f"{why}　復習日 {dates[qid]}")
        else:
            q = fresh(key, rows)
            if not q:
                continue
            rank = 2
            why = "未着手のテーマ" if not stats[key].first else "条件を変えて練習"
            item = Pick(q.id, f"{why}　科目の配分 {weights[topic.subject]:.0%}")
        candidates[key] = (rank, item)

    selected = []
    while candidates:
        fits = [k for k in candidates if TOPICS[k].minutes <= budget]
        if not fits:
            break

        def score(k):
            subject = TOPICS[k].subject
            rank, item = candidates[k]
            return (rank, dates.get(item.qid, date.max), (done[subject]+1)/weights[subject],
                    stats[k].first, TOPICS[k].minutes)

        key = min(fits, key=score)
        _, item = candidates.pop(key)
        selected.append(item)
        done[item.topic.subject] += item.topic.minutes
        budget -= item.topic.minutes
    return selected


def match_topic(text):
    text = normalize(text)
    if any(word in text for word in ("口述", "面接")):
        return None

    def matches_word(word):
        token = normalize(word)
        if token.isascii():
            return re.search(r"(?<![a-z])" + re.escape(token) + r"(?![a-z])", text)
        return token in text

    matches = {key for key, topic in TOPICS.items()
               if any(matches_word(word) for word in topic.aliases)}
    if len(matches) == 1:
        return matches.pop()
    if matches:
        raise ValueError("院試のテーマを一つずつ指定してください。")
    return None
