from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from kit.cli import command
from kit.db import connect
from .deadlines import due
from .targets import targets


def fold(line):
    parts, size = [], 0
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > 75:
            parts.append("\r\n ")
            size = 1
        parts.append(char)
        size += width
    return "".join(parts)


def escape(value):
    return (value.replace("\\", "\\\\").replace("\r", "").replace("\n", "\\n")
            .replace(",", "\\,").replace(";", "\\;"))


def calendar(db, today):
    events = [(r["day"], r["title"], f"task/{r['id']}") for r in due(db)]
    events.extend((r["exam"], r["name"]+" 入試", "exam/"+r["name"]) for r in targets(db))
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//KIT//Study//JA"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for day, title, key in events:
        if not day or day < str(today):
            continue
        start = date.fromisoformat(day)
        end = start + timedelta(days=1)
        uid = uuid5(NAMESPACE_URL, "kit-study/" + key)
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}@kit.local", f"DTSTAMP:{stamp}",
                      f"DTSTART;VALUE=DATE:{start:%Y%m%d}", f"DTEND;VALUE=DATE:{end:%Y%m%d}",
                      "SUMMARY:" + escape(title), "END:VEVENT"])
    lines.append("END:VCALENDAR")
    return "\r\n".join(map(fold, lines)) + "\r\n"


def run(args):
    with connect() as db:
        content = calendar(db, date.today())
    with Path(args.path).expanduser().open("xb") as f:
        f.write(content.encode("utf-8"))
    print("書き出し完了", content.count("BEGIN:VEVENT"), "件")


def register(group):
    command(group, "calendar", "今日以降の試験・未完了の期限をiCalendarに新規保存", run
            ).add_argument("path", metavar="予定.ics")
