"""Daily local reminders and portable calendar alarms."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from kit.commands.budget import minutes
from kit.commands.calendar import fold


def preferences(db):
    db.execute("""CREATE TABLE IF NOT EXISTS reminder(
        id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER, at TEXT,
        sent TEXT DEFAULT '', snooze TEXT DEFAULT '')""")
    row = db.execute("SELECT * FROM reminder WHERE id=1").fetchone()
    if row is None:
        return {"enabled": 0, "at": "20:00", "sent": "", "snooze": ""}
    return dict(row)


def parse_time(value):
    try:
        return datetime.strptime(value.strip(), "%H:%M").time()
    except ValueError:
        raise ValueError("時刻は 20:00 のように入力してください。") from None


def configure(db, enabled, value):
    stamp = parse_time(value).strftime("%H:%M")
    preferences(db)
    db.execute("""INSERT INTO reminder(id, enabled, at) VALUES(1,?,?)
        ON CONFLICT(id) DO UPDATE SET enabled=excluded.enabled, at=excluded.at, snooze=''""",
               (bool(enabled), stamp))


def snooze(db, now):
    later = now + timedelta(minutes=10)
    db.execute("UPDATE reminder SET snooze=? WHERE id=1 AND enabled=1", (later.isoformat(),))


def claim(db, now):
    """Reserve just one reminder across open windows; ignore old missed slots."""
    pref = preferences(db)
    day = now.date()
    if not pref["enabled"]:
        return False
    due = datetime.combine(day, parse_time(pref["at"]))
    if pref["snooze"]:
        later = datetime.fromisoformat(pref["snooze"])
        if later > due or later > now or now - later < timedelta(hours=1):
            due = later
    if not due <= now < due + timedelta(hours=1):
        return False
    if pref["sent"] == str(day) and not pref["snooze"]:
        return False
    if not minutes(db, day):
        return False
    from kit.history import history
    from kit.training.coach import activities
    if integrated(db):
        from kit.exam.cross import candidates, defaults
        if not candidates(db, day, defaults(db)):
            return False
    elif exam_only(db):
        from kit.exam.pilot import plan
        if not plan(db, day):
            return False
    elif targeted(db):
        if not suggestion(db, day):
            return False
    elif (any(row["day"] == str(day) for row in history(db)) or
          any(str(day) in days for days in activities(db).values())):
        return False
    updated = db.execute("""UPDATE reminder SET sent=?, snooze=''
            WHERE id=1 AND enabled=1 AND at=? AND sent=? AND snooze=?""",
                         (str(day), pref["at"], pref["sent"], pref["snooze"]))
    return updated.rowcount == 1


def alarm_calendar(db, at, now):
    """A static calendar cannot read later progress or snoozes."""
    days = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
    start = datetime.combine(now.date(), parse_time(at))
    if start <= now:
        start += timedelta(days=1)
    selected = [days[i] for i in range(7) if minutes(db, now.date() + timedelta(days=i-now.weekday()))]
    if not selected:
        raise ValueError("全曜日が休養日です。学習時間を設定してください。")
    while days[start.weekday()] not in selected:
        start += timedelta(days=1)
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//KIT//Daily Study//JA",
        "BEGIN:VEVENT", f"UID:{uuid4()}@kit.local",
        f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
        f"DTSTART:{start:%Y%m%dT%H%M%S}", "DURATION:PT5M",
        "RRULE:FREQ=WEEKLY;BYDAY=" + ",".join(selected), "SUMMARY:KIT ｜ 今日の1問",
        "DESCRIPTION:5分だけ練習する。英語でも数学でも1問から。",
        "TRANSP:TRANSPARENT", "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:PT0S",
        "DESCRIPTION:KIT ｜ 今日の1問", "END:VALARM", "END:VEVENT", "END:VCALENDAR",
    ]
    return "\r\n".join(map(fold, lines)) + "\r\n"


def targeted(db, enabled=None):
    db.execute("CREATE TABLE IF NOT EXISTS targeted(id INTEGER PRIMARY KEY CHECK(id=1), active INTEGER)")
    if enabled is not None:
        db.execute("INSERT OR REPLACE INTO targeted VALUES(1, ?)", (bool(enabled),))
    row = db.execute("SELECT active FROM targeted WHERE id=1").fetchone()
    return bool(row and row[0])


def suggestion(db, day):
    """Skip completed subjects and prioritize a due problem in the remaining ones."""
    from kit.training.preferences import settings
    from kit.training.coach import activities
    from kit.training.select import daily
    plan = settings(db)
    done = {s for s, days in activities(db).items() if str(day) in days}
    wanted = {key for key, weight in (("code", plan.percent), ("english", 100-plan.percent))
              if weight and key not in done}
    if not wanted:
        return None
    share = plan.percent/100 if len(wanted) == 2 else float("code" in wanted)
    choices = daily(db, day, max(15, plan.minutes), coding_share=share)
    return choices[0] if choices else None


def exam_only(db, enabled=None):
    db.execute("CREATE TABLE IF NOT EXISTS exam_notification(id INTEGER PRIMARY KEY, active INTEGER)")
    if enabled is not None:
        db.execute("INSERT OR REPLACE INTO exam_notification VALUES(1, ?)", (bool(enabled),))
    row = db.execute("SELECT active FROM exam_notification WHERE id=1").fetchone()
    return bool(row and row[0])


def integrated(db, enabled=None):
    db.execute("CREATE TABLE IF NOT EXISTS cross_notification(id INTEGER PRIMARY KEY, active INTEGER)")
    if enabled is not None:
        db.execute("INSERT OR REPLACE INTO cross_notification VALUES(1, ?)", (bool(enabled),))
    row = db.execute("SELECT active FROM cross_notification WHERE id=1").fetchone()
    return bool(row and row[0])
