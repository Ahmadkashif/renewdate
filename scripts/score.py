"""Compare the reader with the lawyers' answers on one side of the split: python scripts/score.py design [show]"""
import re
import sys
from collections import Counter
from datetime import date, timedelta

sys.path[:0] = ["scripts", "src"]
from load import contracts
from renewdate.dates import Length, dates, lengths, move
from renewdate.reader import read, sentences


def when(s):
    m = re.fullmatch(r"(\d+)/(\d+)/(\d+)", s)
    if not m:
        return "open" if s.lower() == "perpetual" else None if not s else "unclear"
    a, b, y = map(int, m.groups())
    if a > 12:
        a, b = b, a
    return date(y if y > 99 else y + (1900 if y > 60 else 2000), a, b) if a <= 12 else "unclear"


def long(s):
    m = re.fullmatch(r"\W*(\d+)\W*(day|week|month|year)s?\W*", s, re.I)
    return Length(int(m[1]), m[2].lower()) if m else None


def days(n):
    return n.n * {"day": 1, "week": 7, "month": 30.4, "year": 365}[n.unit]


def simple(text):
    """The simple rule: the first sentence about the term, its last date, or its first length added to the first date."""
    first = dates(" ".join(sentences(text)))
    for s in sentences(text):
        if re.search(r"\bterm\b", s, re.I) and re.search(r"commence|continue|effect|expire|period|initial", s, re.I) and (dates(s) or lengths(s)):
            return dates(s)[-1][2] if dates(s) else move(first[0][2], lengths(s)[0][2]) if first else None
    return None


def simple_notice(text):
    """The simple rule: the first sentence with renew and notice, and its last length in days or months."""
    for s in sentences(text):
        if re.search("renew", s, re.I) and re.search("notice|notif", s, re.I) and lengths(s):
            return lengths(s)[-1][2]
    return None


def rows(side):
    out = []
    for c in contracts():
        if c["side"] == side:
            r = read(c["text"])
            out.append(c | {"want_end": when(c["end"]), "want_start": when(c["start"]) or when(c["signed"]), "want_notice": long(c["notice"]), "got": r, "simple": simple(c["text"]), "simple_notice": simple_notice(c["text"])})
    return out


def tally(R):
    out = {}
    near = lambda a, b, k=1: isinstance(a, date) and isinstance(b, date) and abs((a - b).days) <= k
    same = lambda a, b: bool(a and b) and abs(days(a) - days(b)) <= 2
    E = [r for r in R if isinstance(r["want_end"], date)]
    n = len(E)
    out["dated"] = {"contracts": n, "right": sum(near(r["got"]["end"], r["want_end"]) for r in E), "exact": sum(r["got"]["end"] == r["want_end"] for r in E), "wrong_date": sum(bool(r["got"]["end"]) and not near(r["got"]["end"], r["want_end"]) for r in E),
                    "called_open": sum(r["got"]["end_how"] == "open" for r in E), "simple_right": sum(near(r["simple"], r["want_end"]) for r in E), "simple_wrong": sum(bool(r["simple"]) and not near(r["simple"], r["want_end"]) for r in E),
                    "start_right": sum(near(r["got"]["start"], r["want_start"]) for r in E if isinstance(r["want_start"], date)), "with_start": sum(isinstance(r["want_start"], date) for r in E)}
    U = [r for r in E if r["got"]["end"] and not r["got"]["check"]]
    out["dated"] |= {"no_doubt": len(U), "no_doubt_right": sum(near(r["got"]["end"], r["want_end"]) for r in U)}
    O = [r for r in R if r["want_end"] == "open"]
    out["open"] = {"contracts": len(O), "right": sum(r["got"]["end_how"] == "open" for r in O), "given_a_date": sum(bool(r["got"]["end"]) for r in O)}
    B = [r for r in R if r["want_end"] is None]
    out["blank"] = {"contracts": len(B), "given_a_date": sum(bool(r["got"]["end"]) for r in B), "no_doubt": sum(bool(r["got"]["end"]) and not r["got"]["check"] for r in B)}
    N = [r for r in R if r["want_notice"]]
    out["notice"] = {"contracts": len(N), "right": sum(same(r["got"]["notice"], r["want_notice"]) for r in N), "wrong": sum(bool(r["got"]["notice"]) and not same(r["got"]["notice"], r["want_notice"]) for r in N),
                     "simple_right": sum(same(r["simple_notice"], r["want_notice"]) for r in N)}
    Z = [r for r in R if not r["notice"]]
    out["no_notice"] = {"contracts": len(Z), "given": sum(bool(r["got"]["notice"]) for r in Z), "simple_given": sum(bool(r["simple_notice"]) for r in Z)}
    L = [r for r in E if r["want_notice"]]
    out["both"] = {"contracts": len(L), "right": sum(near(r["got"]["end"], r["want_end"]) and same(r["got"]["notice"], r["want_notice"]) for r in L), "simple_right": sum(near(r["simple"], r["want_end"]) and same(r["simple_notice"], r["want_notice"]) for r in L),
                   "wrong_day": sum(bool(r["got"]["end"] and r["got"]["notice"]) and not (near(r["got"]["end"], r["want_end"]) and same(r["got"]["notice"], r["want_notice"])) for r in L)}
    W = [(r, long(re.sub(r"(?i)^succ?essi[vn]e?\s*", "", r["renewal"]))) for r in R]
    W = [(r, n) for r, n in W if n]
    out["renewal"] = {"contracts": len(W), "found": sum(r["got"]["renews"] for r, _ in W), "right": sum(same(r["got"]["every"], n) for r, n in W), "wrong": sum(bool(r["got"]["every"]) and not same(r["got"]["every"], n) for r, n in W)}
    V = [r for r in R if not r["renewal"]]
    out["no_renewal"] = {"contracts": len(V), "said_it_renews": sum(r["got"]["renews"] for r in V)}
    return out


if __name__ == "__main__":
    R = rows(sys.argv[1])
    for k, v in tally(R).items():
        print(k, v)
    if "show" in sys.argv:
        k = 0
        for r in R:
            g, w = r["got"], r["want_end"]
            if isinstance(w, date) and not (g["end"] and abs((g["end"] - w).days) <= 1):
                k += 1
                if k > 45:
                    break
                print(f"\n# {r['name'][:40]} WANT {w} start {r['want_start']} | GOT {g['end']} {g['end_how']} {g['length']} start {g['start']} ({g['start_from']})\n   lawyers: {r['end_clause'][:260]}\n   ours: {(g['end_sentence'] or '')[:260]}")
