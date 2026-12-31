"""renewdate read FILE, or renewdate demo"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

from .reader import cancel, read

HERE = Path(__file__).parent / "data"
NOTE = "This is a reading aid, not legal advice. Check each date against the quoted sentence."


def look(text: str, today: date) -> dict:
    r = read(text)
    return r | cancel(r, today)


def nice(d: date | None) -> str:
    return f"{d.day} {d:%B %Y}" if d else "not found"


def answer(r: dict, today: date) -> str:
    if r["last_day"] and not r["too_late"]:
        return f"Last day to cancel: {nice(r['last_day'])} ({(r['last_day'] - today).days} days left)"
    if r["last_day"]:
        return f"Too late for this term: the last day to cancel was {nice(r['last_day'])}." + (f" It renews on its own. The next last day is {nice(r['next_last_day'])}." if r["next_last_day"] else "")
    if r["end_how"] == "open":
        return "No end date: it runs until someone ends it."
    if not r["end"]:
        return "No end date found. Read the contract yourself."
    if r["renews"]:
        return f"It renews by itself after {nice(r['term_end'])}, and no notice period was found. Read that part yourself."
    return f"It ended on {nice(r['end'])}, and no automatic renewal was found." if r["end"] < today else f"It ends on {nice(r['end'])}, and no automatic renewal was found."


def show(r: dict, today: date) -> str:
    cut = lambda s: s if len(s) < 330 else s[:325] + " ..."
    out = [answer(r, today), f"start: {nice(r['start'])}" + (f" ({r['start_from']})" if r["start_from"] else "")]
    if r["end"]:
        out.append(f"first end: {nice(r['end'])} ({'written in the contract' if r['end_how'] == 'written' else 'start plus ' + str(r['length'])})")
    if r["end_sentence"]:
        out.append(f'  "{cut(r["end_sentence"])}"')
    if r["renews"]:
        out += [f"renews by itself: {'every ' + str(r['every']) if r['every'] else 'yes, length not found'}" + (f", current term ends {nice(r['term_end'])}" if r["term_end"] else ""), f'  "{cut(r["renew_sentence"])}"']
    if r["notice"]:
        out += [f"notice needed: {r['notice']}"] + ([f'  "{cut(r["notice_sentence"])}"'] if r["notice_sentence"] != r["renew_sentence"] else [])
        if r["notice"].business:
            out.append("CHECK: business days leave out weekends here, but not public holidays")
    return "\n".join(out + [f"CHECK: {c}" for c in r["check"]])


def plain(r: dict) -> dict:
    return {k: v.isoformat() if isinstance(v, date) else v if v is None or isinstance(v, (bool, str, list)) else str(v) for k, v in r.items()}


def calendar_file(title: str, r: dict, today: date) -> str:
    """An iCalendar file with the last day to cancel (and a reminder 30 days before) and the end of the term."""
    safe = lambda s: s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//renewdate//EN"]
    last = r["next_last_day"] or (None if r["too_late"] else r["last_day"])
    end = None if r["end_how"] == "open" or not r["term_end"] or r["term_end"] < today else r["term_end"]
    quote = r["notice_sentence"] or r["renew_sentence"] or ""
    doubt = "".join(f"\nCHECK: {c}" for c in r["check"])
    for d, what, why, remind in ((last, f"Last day to cancel: {title}", quote, True), (end, f"Term ends: {title}", r["end_sentence"] or "", False)):
        if d:
            uid = hashlib.sha256(f"{title}{what}{d}".encode()).hexdigest()[:24]
            lines += ["BEGIN:VEVENT", f"UID:{uid}@renewdate", f"DTSTAMP:{today:%Y%m%d}T000000Z", f"DTSTART;VALUE=DATE:{d:%Y%m%d}", "SUMMARY:" + safe(what), "DESCRIPTION:" + safe(f'The contract says: "{why}"{doubt}\n{NOTE}')]
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P30D", "DESCRIPTION:" + safe(what), "END:VALARM"] if remind else []
            lines.append("END:VEVENT")
    return "".join(fold(x) + "\r\n" for x in [*lines, "END:VCALENDAR"])


def fold(line: str) -> str:
    """Calendar files allow 75 bytes a line. Longer ones go on after a space."""
    out, now = [], ""
    for ch in line:
        if len((now + ch).encode()) > 74:
            out.append(now)
            now = " "
        now += ch
    return "\r\n".join([*out, now])


def demo(out: Path) -> str:
    from .page import page

    d = json.loads((HERE / "example.json").read_text())
    today = date.fromisoformat(d["today"])
    got = [look(x["text"], today) for x in d["contracts"]]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(d["contracts"], got, today, json.loads((HERE / "results.json").read_text())))
    (out.parent / "copier-lease.ics").write_bytes(calendar_file(d["contracts"][0]["title"], got[0], today).encode())
    return "\n\n".join([f"Made-up contracts, read as if today were {nice(today)}:", *(f"== {x['title']}\n{show(r, today)}" for x, r in zip(d["contracts"], got)), NOTE, f"Page written to {out}, calendar file to {out.parent / 'copier-lease.ics'}"])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="renewdate", description="Find when a contract ends, whether it renews by itself, and the last day to cancel.")
    sub = p.add_subparsers(dest="do", required=True)
    s = sub.add_parser("read", help="read one contract as plain text (use - for standard input)")
    s.add_argument("file")
    s.add_argument("--today", type=date.fromisoformat, default=None, help="pretend today is YYYY-MM-DD")
    s.add_argument("--ics", help="also write a calendar file here")
    s.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="read made-up contracts and write demo/index.html")
    d.add_argument("--out", default="demo/index.html")
    a = p.parse_args(argv)
    if a.do == "demo":
        print(demo(Path(a.out)))
        return 0
    try:
        text = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8", errors="replace")
        if len(text.split()) < 15:
            raise ValueError("there is too little text to read")
        today = a.today or date.today()
        r = look(text, today)
        if a.ics:
            Path(a.ics).write_bytes(calendar_file("contract" if a.file == "-" else Path(a.file).stem, r, today).encode())
    except (OSError, ValueError) as e:
        print(f"renewdate: {e}", file=sys.stderr)
        return 2
    print(json.dumps(plain(r), ensure_ascii=False) if a.json else show(r, today) + "\n" + NOTE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
