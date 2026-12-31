"""Dates and lengths of time: finding them in text, and doing the arithmetic."""
from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m} | {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m} | {"sept": 9}
M = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\b\.?"
DAY = r"\d{1,2}\s?(?:st|nd|rd|th)?"
DATE = re.compile(
    rf"\b(?P<m1>{M})\s*(?P<d1>{DAY})\s*,?\s*(?P<y1>(?:19|20)\d\d)\b"
    rf"|\b(?P<d2>{DAY})\s*(?:day\s+of\s+)?(?P<m2>{M})\s*,?\s*(?P<y2>(?:19|20)\d\d)\b"
    r"|\b(?P<y3>(?:19|20)\d\d)-(?P<m3>\d\d)-(?P<d3>\d\d)\b"
    r"|(?<![\d/])(?P<m4>\d{1,2})/(?P<d4>\d{1,2})/(?P<y4>(?:19|20)?\d\d)(?![\d/])", re.I)

ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
W = "(?:" + "|".join(sorted([*ONES, *TENS, "hundred"], key=len, reverse=True)) + ")"
WORDS = rf"{W}(?:[\s-]+(?:and\s+)?{W})*"
SPAN = re.compile(
    rf"\b(?:(?P<w>{WORDS})(?:st|nd|rd|th)?[\s-]*(?:\(\s*(?P<p>\d+)\s*\))?|(?P<n>\d+)(?:st|nd|rd|th)?(?:\s*\(\s*(?:{WORDS}|\d+)\s*\))?)\s*\)?[\s-]*"
    r"(?P<kind>calendar|business|working|full|consecutive|additional|contract)?[\s-]*(?P<u>day|week|month|year)(?:s|\(s\))?\b(?:['’]s?)?(?:\s*\(\s*(?P<p2>\d+)\s*\))?", re.I)


@dataclass(frozen=True)
class Length:
    n: int
    unit: str
    business: bool = False

    def __str__(self) -> str:
        return f"{self.n} {'business ' if self.business else ''}{self.unit}{'' if self.n == 1 else 's'}"


def number(words: str) -> int:
    total = 0
    for w in re.findall(W, words.lower()):
        total = max(total, 1) * 100 if w == "hundred" else total + ONES.get(w, 0) + TENS.get(w, 0)
    return total


def dates(text: str) -> list[tuple[int, int, date]]:
    out = []
    for m in DATE.finditer(text):
        g = next({k[0]: v for k, v in m.groupdict().items() if k[1] == i} for i in "1234" if m["y" + i])
        month = int(g["m"]) if g["m"].isdigit() else MONTHS[g["m"].lower().rstrip(".")]
        year = int(g["y"]) + (0 if len(g["y"]) == 4 else 1900 if int(g["y"]) > 60 else 2000)
        try:
            out.append((m.start(), m.end(), date(year, month, int(re.match(r"\d+", g["d"])[0]))))
        except ValueError:
            pass
    return out


def lengths(text: str) -> list[tuple[int, int, Length]]:
    out = []
    for m in SPAN.finditer(text):
        n = int(m["p"] or m["p2"] or m["n"] or number(m["w"]))
        if re.match(r"\w+(st|nd|rd|th|first|second|third)\b", m.group(0), re.I) and m["u"].lower() != "year" or re.match(r"\W*of\s+" + M, text[m.end():], re.I):
            continue  # "the 1st day of June" is a date, not a length
        if 0 < n < 1000:
            out.append((m.start(), m.end(), Length(n, m["u"].lower(), (m["kind"] or "").lower() in ("business", "working"))))
    return out


def move(d: date, by: Length, sign: int = 1) -> date:
    """Move a date by a length. A month that is too short uses its last day."""
    if by.unit in ("day", "week"):
        if not by.business:
            return d + timedelta(days=sign * by.n * (7 if by.unit == "week" else 1))
        left = by.n
        while left:
            d += timedelta(days=sign)
            left -= d.weekday() < 5
        return d
    months = d.year * 12 + d.month - 1 + sign * by.n * (12 if by.unit == "year" else 1)
    y, m = divmod(months, 12)
    return date(y, m + 1, min(d.day, calendar.monthrange(y, m + 1)[1]))


def terms(end: date, every: Length | None, today: date) -> date:
    """The end of the term that is running on the given day."""
    k, now = 1, end
    while every and now < today and k < 500:
        now, k = move(end, Length(every.n * k, every.unit)), k + 1
    return now
