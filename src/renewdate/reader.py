"""Read a contract: when it starts and ends, whether it renews by itself, and how much notice stops that."""
from __future__ import annotations

import re
from datetime import date, timedelta

from .dates import DATE, SPAN, Length, dates, lengths, move, terms

SHORT = re.compile(r"(?:\b(?:Inc|Ltd|Co|Corp|No|Nos|Sec|Section|Art|Mr|Ms|Dr|vs|St|U\.S|L\.P|N\.A|i\.e|e\.g)\.|(?:^|[\s.])[A-Z]\.|(?:^|\s)\(?\d{1,2}(?:\.\d+)*\.)$")
I = re.I


FOOTER = re.compile(r"Source:[^\n]{3,90}?,\s*[\w-]+(?:/A)?\s*,\s*\d{1,2}/\d{1,2}/\d{4}|\bPage \d+ of \d+\b|\bPage \d+\s*\n", re.I)


def sentences(text: str) -> list[str]:
    text = re.sub(r"(?<=\d)(s ?t|n ?d|r ?d|t ?h)\b(?= day| of|,|\s+(?:19|20)\d\d)", "th", FOOTER.sub(" ", text))
    text = re.sub(r"\b(of|on|as of)(\d{1,2} [A-Z][a-z]+ (?:19|20)\d\d)", r"\1 \2", text)
    text = re.sub(r"\s+", " ", re.sub(r"<omitted>|[\u200b\ufeff]|[-_=*]{3,}", " ", text)).replace("“", '"').replace("”", '"').replace("’", "'")
    out, start = [], 0
    for m in re.finditer(r"[.!?][\"')\]]*\s+(?=[A-Z\"'(\[\d])", text):
        piece = text[start:m.end()].strip()
        if SHORT.search(piece[-10:]) and len(piece) < 400 or len(piece) < 25:
            continue
        out.append(piece)
        start = m.end()
    out += [text[start:].strip()] if text[start:].strip() else []
    # A long sentence is a list of clauses. Read those one by one.
    return [p.strip() for s in out for p in (re.split(r"(?<=;)\s+|\s+(?=\d{1,2}(?:\.\d{1,2})*\.? +(?:TERM|Term|DURATION|Duration)\b)", s) if len(s) > 350 else [s]) if p.strip()]


SUBJECT = re.compile(r"\b(initial |primary |original |base )?term (of|for|hereof)\b|\bterm\b[^.]{0,30}(shall|will|is|commence|begin)|\bthis [\w ]{0,30}(agreement|contract|lease|license|jsma|amendment|appointment)\b[^.]{0,200}(commence|continue|effect|expire|remain|terminate|valid|in force|is for|conclude)|\b(initial|contract|services|cooperation|sponsorship) (term|period)\b|\bjoint venture shall commence|\bterm\b\s*[:.]|\(?the \"(initial )?term\"", I)
EVENT = re.compile(r"\b(after|following|from|upon|of|on)\s+(the\s+|such\s+|its\s+)?(date (on|upon) which|date of (the )?(first|receipt|delivery|launch|installation|closing)|\w* ?(first|initial) (commercial|sale|delivery|shipment)|[\w ]{0,30}?(launch|acceptance|installation|delivery|ready|opening|closing|regulatory approval|commercial sale|go-live|approval|commencement|completion)( date)?\b)", I)
EITHER = re.compile(r"\b(earlier|earliest|later|latest|sooner) (of|to occur)\b", I)
STAY = re.compile(r"\b(continue|remain|commenc\w+|begin\w*|expir\w+|in (full )?(force|effect)|initial term|effective|for a (term|period)|terminat\w+ on|end\w* on|valid)\b", I)
OFF = re.compile(r"surviv|confidential|warrant|insur|invoice|\bpay(ment|able|s)?\b|\bfees?\b|non-?compet|not compete|\bcure\b|breach|indemnif|audit|records|following (the )?(termination|expiration)|after (the )?(termination|expiration)|sell-?off|\boption(s|ee)?\b|shares|purchase order|royalt|forecast", I)
UNTIL = re.compile(r"\b(until|through|thru|to and including|expir\w*|terminat\w*|end|ends|ending|ended|conclud\w*|to)\b|\s[-\u2013\u2014]\s", I)
FROM = re.compile(r"\b(commenc\w*|begin\w*|start\w*|from|dated|effective (on|as of|from|date)|as of|made|entered)\b", I)
NTH = {w: i for i, w in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth".split(), 1)} | {"twentieth": 20}
YEARLY = re.compile(r"\b(?:(" + "|".join(NTH) + r")(?:\s*\(\s*\d+\s*\w*\s*\))?|(\d+)(?:st|nd|rd|th))\s+(?:annual |year |yearly )?anniversary", I)
AGAIN = re.compile(r"\b(renew\w*|exten(?:d|sion)\w*|successive|additional|thereafter|renewal)\b", I)
OPEN = re.compile(r"\bperpetu|\bindefinite|\bunlimited (period|term)|\b(until|till)\b[^.;,]{0,50}\bterminated\b|\buntil (its |the )?termination|until (either|any|one|such time)[^.;]{0,80}(terminat|notice)|(so|as) long as", I)
AUTO = re.compile(r"automatic\w*[^.;]{0,60}(renew|extend|roll|continu)|(renew|extend)\w*[^.;]{0,40}automatic|(shall|will|to) (thereafter )?(be )?(deemed )?(renew|extend)(ed)?\b[^.;]{0,120}(successive|additional|further|unless|year[- ]to[- ]year|annual|each)|(evergreen|year[- ]to[- ]year|successive)[^.;]{0,100}(unless|until)|unless[^.;]{0,140}(not|non|against)[- ](to |be |wish to |intend to )?(renew|extend)", I)
AGREED = re.compile(r"renewal option|elects? to (renew|extend)|exercis|(mutual\w*|written) (agree|consent|agreement)|may (be )?(renew|extend)|option to (renew|extend)|right to (renew|extend)|upon agreement", I)
STOP = re.compile(r"\bunless\b|notice|notif|\badvise|in writing|written|inform", I)
NOT_AGAIN = re.compile(r"renew|extend|extension|then[- ]current|prior to (the )?(end|expir)|before (the )?(end|expir)|end of (the|any|each)|expiration|anniversary|terminat", I)


def starting(text: str, sents: list[str]) -> tuple[date, str, str] | None:
    """The date the contract starts: (date, sentence, how it was found)."""
    flat = " ".join(sents)
    d = DATE.pattern
    named = "(?:effective|commencement|start) date"
    ways = [
        (rf"(?P<x>{d})[^.;]{{0,40}}?\(?(?:the |hereinafter |collectively )*[^.;()]{{0,30}}\"[^\"]{{0,20}}{named}\"", "the stated effective date"),
        (rf"\"?{named}\"?\s*(?:\)|:|means|shall mean|shall be|is|of this agreement (?:is|shall be))[^.;]{{0,40}}?(?P<x>{d})", "the stated effective date"),
        (rf"(?:effective|commenc\w+|beginning|starting)(?: as of| on| from)?,?(?: the)? (?P<x>{d})", "the date it takes effect"),
        (rf"(?:entered into|made|dated|executed|agreement|contract)[^.;]{{0,120}}?(?:as of|on|this|dated|the|effective)?,? ?(?P<x>{d})", "the date it was made"),
    ]
    named_groups = re.compile(r"\(\?P<[a-z]\d>")
    for k, (p, how) in enumerate(ways):
        m = next((m for m in re.finditer(named_groups.sub("(?:", p), flat if k < 2 else flat[:6000], I) if dates(m["x"])), None)
        if m:
            at = m.start("x")
            return dates(m["x"])[0][2], near(flat, at), how
    for part, how in ((flat[:3000], "the first date in the contract"), (flat[-3000:], "the date by the signatures")):
        got = dates(part)
        if got:
            return got[0][2], near(part, got[0][0]), how
    return None


def near(flat: str, at: int) -> str:
    a = max(0, at - 110)
    piece = flat[a:at + 90]
    return ("... " if a else "") + (piece if not a else piece[piece.find(" ") + 1:]).strip() + " ..."


def ending(s: str, start: date | None) -> tuple[date | None, str, Length | None, int] | None:
    """What one sentence says about the end: (date or None for no end, how, length, place)."""
    ds = dates(s)
    limit = len(s)
    for m in AGAIN.finditer(s):
        if not re.search(r"\b(unless|sooner|mutually|earlier|or|not|as|and|if|be)\W+(\w+\W+){0,3}$", s[max(0, m.start() - 40):m.start()], I) and not (m.group(0).lower().startswith(("extend", "additional")) and re.match(r" (for|until|through|to)\b| term of|( \w+)? \(?\w+\)? year", s[m.end():], I)):
            limit = m.start()
            break
    for a, b, d in ds:
        if a >= limit:
            break
        cue = [(m.start(), 1) for m in UNTIL.finditer(s, max(0, a - 70), a)] + [(m.start(), 0) for m in FROM.finditer(s, max(0, a - 70), a)]
        if cue and max(cue)[1] and not re.search(r"[;]", s[max(cue)[0]:a]):
            return d, "written", None, a
    ls = [(m.start(), m.end(), Length(NTH[m[1].lower()] if m[1] else int(m[2]), "year")) for m in YEARLY.finditer(s)] + [x for x in lengths(s)]
    forever = OPEN.search(s[:limit])
    for a, b, n in ls:
        if forever and forever.start() < a:
            break
        before, after = s[max(0, a - 90):a], s[b:b + 70]
        if a >= limit or not n.n or n.business or re.search(r"\b(notice|(?<!day )prior|within|less than|every|each|consecutive)\b", before[-28:] + " " + after[:22], I) or re.match(r"\W*(\w+\W+){0,2}(notice|prior|before)", after, I):
            continue
        if re.search(r"\b(for|of|be|is|term|period|until|continue|through|upon|on|expires?|in|a|an|the|than|lasts?|and|least)\b[\s\"(:,]*((the|a|an|additional|initial|full|period of|term of)\b\s*)*$|[:.]\s*$", before, I) or re.search(r"anniversary|from|after|following|commencing|beginning|term", after, I):
            base = next((d for x, y, d in ds if re.search(r"\b(commenc\w*|begin\w*|start\w*|from|effective|after|following|anniversary of|as of)\W*(\w+\W+){0,3}$", s[:x], I)), start)
            if not base:
                return None, "no start", n, a
            try:
                return move(base, n), "counted", n, a
            except (ValueError, OverflowError):
                continue
    m = OPEN.search(s[:limit]) or (not ds and OPEN.search(s))
    if m:
        return None, "open", None, m.start()
    return None


def score(s: str, before: str, at: int) -> float:
    """How much a sentence looks like the one that sets the length of the contract, judged by the words around the date or length."""
    w = s[max(0, at - 260):at + 90]
    lead = s[max(0, at - 260):at]
    v = 2.0 * bool(SUBJECT.search(w)) + 1.0 * min(2, len({m.group(0).lower() for m in STAY.finditer(w)})) - 1.5 * min(2, len(OFF.findall(w)))
    v += 1.5 * bool(re.search(r"initial term|contract period|\"term\"|term of (this|the) \w* ?agreement|end of term", w, I))
    v += 1.5 * bool(re.search(r"(^|[\d.)\s])\W*(initial )?(term|duration|term (and|&) termination|term of (the )?agreement|contract period)\s*[.:;-]", before[-50:] + " " + s[:50], I))
    v -= 3.0 * bool(re.search(r"by and between|\bwhereas\b|made and entered|contract year\"|calendar year\"|interest period\"|\"year\"|each of the parties", w, I))
    v -= 3.0 * bool(re.search(r"\b(during|throughout|within) (the|this|any) ([\w ]{0,20})\bterm\b|(from|before|(?<!day )prior to|after|following) (the |its |any )?(end|expir\w+|terminat\w+)|(first|last|every|each) (\w+ )?$", lead[-150:], I))
    v -= 2.0 * bool(re.match(r"\W*[\d.() ]*(renewal|the initial term shall automatically|following|thereafter|after|if|upon|in the event|either party)\b", s, I) or AGAIN.match(re.sub(r"^\W+", "", s)))
    return v


FLOOR = 3.0


def read(text: str) -> dict:
    sents = sentences(text)
    begin = starting(text, sents)
    start = begin[0] if begin else None
    found = []
    for i, s in enumerate(sents):
        if len(s) > 3000 or not (DATE.search(s) or SPAN.search(s) or YEARLY.search(s) or OPEN.search(s)):
            continue
        e = ending(s, start)
        v = score(s, sents[i - 1] if i else "", e[3]) if e else 0
        if v >= FLOOR and (SUBJECT.search(s[max(0, e[3] - 260):e[3] + 90]) or re.search(r"\b(term|duration)\b", (sents[i - 1][-60:] if i else "") + s[:40], I)):
            found.append((v + {"written": 2.5, "counted": 1, "no start": 0, "open": -0.5}[e[1]], -i, s, e))
    named = re.compile(r"\"?(expiration date|expiry date|termination date|end date|(initial |contract )?(term|period))\"?\s*(:|\bmeans?|shall mean|is)", I)
    for i, s in enumerate(sents):
        m = named.search(s)
        if m and "date" in m[1].lower() and dates(s[m.end():m.end() + 80]):
            found.append((6.0, -i, s, (dates(s[m.end():m.end() + 80])[0][2], "written", None, 0)))
    best = max(found, key=lambda f: f[:2], default=None)
    out = {"start": start, "start_from": begin and begin[2], "start_sentence": begin and begin[1], "end": None, "end_how": "not found", "length": None, "end_sentence": None, "check": [], "renews": False, "every": None, "renew_sentence": None, "notice": None, "notice_sentence": None}
    if best:
        d, how, n, _ = best[3]
        out |= {"end": d, "end_how": how, "length": n, "end_sentence": best[2]}
        out["check"] = doubts(best, found, begin)
    at = -best[1] if best else None
    again = []
    for i, s in enumerate(sents):
        m = AUTO.search(s)
        if m and not re.search(r"lease of|letter of credit|insurance|purchase order|domain name|\bcur(e|es|ing|able)\b|force majeure|\bdelay|standstill|securities|indemni|clickthrough|\bwhereas\b|time for performance", s, I) and not (AGREED.search(s) and not re.search("automatic", s, I)):
            again.append((bool(re.search(r"agreement|term|contract", s, I)) + bool(re.search("automatic", s, I)) + (at is not None and abs(i - at) < 6) * 2 + 3 * bool(warning(s)), -i, s, m))
    if again:
        _, i, s, m = max(again, key=lambda x: x[:2])
        i = -i
        out |= {"renews": True, "renew_sentence": s}
        # Only lengths written after the word renew or extend, or just before it as in "a one year renewal".
        at_word = s.lower().find("renew" if "renew" in s.lower() else "exten")
        ls = [n for a, b, n in lengths(s) if b > at_word - 60 and a != (best[3][3] if best and best[2] == s else -1) and n.unit != "day" and not re.search(r"notice|prior|before", s[b:b + 30], I) and not re.search(r"at least|less than|within", s[max(0, a - 25):a], I)]
        yearly = Length(1, "year") if re.search(r"annual renew|automatic\w* annual|renew\w* annually|annually renew", s, I) else None
        out["every"] = yearly or ls[0] if yearly or ls else Length(1, "year") if re.search(r"year[- ]to[- ]year|annual|yearly|one[- ]year|each year|anniversary|additional year", s, I) else Length(1, "month") if re.search("month[- ]to[- ]month", s, I) else out["length"] if re.search(r"(like|same|equal|similar|successive) (term|period|length|duration)", s, I) else None
        close = [s, *sents[i + 1:i + 4], *sents[max(0, i - 2):i]]
        for t in close + [t for t in sents if re.search(r"non-? ?renew|not (to |wish to |be )?(renew|extend)|against renew", t, I)]:
            n = warning(t)
            if n:
                out |= {"notice": n, "notice_sentence": t}
                break
    return out


def doubts(best: tuple, found: list, begin: tuple | None) -> list[str]:
    """Reasons to look at the contract before trusting the end date."""
    _, _, s, (d, how, n, at) = best
    out = []
    if not d:
        return out
    if how == "counted":
        if EVENT.search(s[at:at + 160]) or EVENT.search(s[max(0, at - 90):at]):
            out.append("the length is counted from an event, and its real date may not be in the contract")
        if begin and begin[2] in ("the first date in the contract", "the date by the signatures"):
            out.append("the start date is a guess: " + begin[2])
    if EITHER.search(s[max(0, at - 90):at + 60]):
        out.append("the end is the earlier or later of several things")
    if any(f[0] >= best[0] - 1.5 and f[3][0] and abs((f[3][0] - d).days) > 1 for f in found):
        out.append("another sentence points to a different end date")
    return out


def warning(s: str) -> Length | None:
    """How long before the end notice must be given, if this sentence says so."""
    if not (STOP.search(s) and NOT_AGAIN.search(s)) or re.search(r"certificates|coverages?\b|proposal|annual meeting", s, I) or re.search(r"\bcure|breach|default|stockholder|meeting|at any time", s, I) and not re.search(r"renew|extend|extension|end of the|current term", s, I):
        return None
    for a, b, n in lengths(s):
        if re.search(r"(at least|less than|later than|fewer than|within|minimum of|than|upon|by|with|giving|provid\w+|a|an|the|prior to)\W*(the |a |an )?(\w+ )?\W*$", s[max(0, a - 40):a], I) and re.search(r"^\W*(calendar |days )?\W*(\w+\W+){0,3}(prior|before|advance|notice|preceding|in advance|written)", s[b:b + 60], I):
            if n.unit != "year" or re.search("notice|prior|before", s[b:b + 25], I):
                return n
    return None


def cancel(r: dict, today: date) -> dict:
    """The term running today, the last day to stop the next one, and whether that day has passed."""
    out = {"term_end": None, "last_day": None, "too_late": False, "next_last_day": None}
    if not r["end"]:
        return out
    every = r["every"] if r["renews"] else None
    out["term_end"] = end = terms(r["end"], every, today)
    if r["renews"] and r["notice"]:
        def last(e: date) -> date:
            # A term counted from a start date can be read as ending one day before the anniversary, so the earlier day is used.
            return move(e - timedelta(days=1) if r["end_how"] == "counted" else e, r["notice"], -1)

        out["last_day"] = last(end)
        if out["last_day"] < today:
            out["too_late"] = True
            out["next_last_day"] = last(terms(r["end"], every, end + timedelta(days=1))) if every else None
    return out
