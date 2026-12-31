import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pytest

from renewdate.cli import HERE, answer, look, main
from renewdate.dates import Length, dates, lengths, move, terms
from renewdate.reader import read, sentences

ROOT = Path(__file__).parent.parent
D = json.loads((HERE / "example.json").read_text())
EX = {x["title"]: x["text"] for x in D["contracts"]}
TODAY = date.fromisoformat(D["today"])


# 1. dates and lengths
@pytest.mark.parametrize("text,want", [("June 30, 2010", date(2010, 6, 30)), ("30 June 2010", date(2010, 6, 30)), ("the 1st day of June, 2004", date(2004, 6, 1)), ("7/11/06", date(2006, 7, 11)), ("2027-02-28", date(2027, 2, 28)), ("Sept. 3, 1999", date(1999, 9, 3))])
def test_dates(text, want):
    assert [d for _, _, d in dates(f"ends on {text} at noon")] == [want]


def test_impossible_dates_are_skipped():
    assert dates("June 31, 2010") == []
    assert read("This Agreement is made as of June 31, 2010 by two parties. The term of this Agreement shall end on May 1, 2012.")["end"] == date(2012, 5, 1)


@pytest.mark.parametrize("text,want", [("three (3) years", "3 years"), ("one hundred twenty (120) days", "120 days"), ("ninety days", "90 days"), ("twenty-four months", "24 months"), ("a 6-month period", "6 months"), ("ten business days", "10 business days")])
def test_lengths(text, want):
    assert [str(n) for _, _, n in lengths(text)] == [want]


def test_day_of_the_month_is_not_a_length():
    assert lengths("this 1st day of June, 2004") == []


# 2. arithmetic
def test_arithmetic():
    assert move(date(2024, 1, 31), Length(1, "month")) == date(2024, 2, 29)
    assert move(date(2024, 2, 29), Length(1, "year")) == date(2025, 2, 28)
    assert move(date(2027, 3, 1), Length(3, "day", True), -1) == date(2027, 2, 24)
    assert move(date(2027, 1, 15), Length(2, "month"), -1) == date(2026, 11, 15)


def test_terms_do_not_drift():
    """Renewing monthly from the 31st must come back to the 31st."""
    assert terms(date(2026, 1, 31), Length(1, "month"), date(2026, 3, 15)) == date(2026, 3, 31)


# 3. whole contracts
def test_counted_end_and_last_day():
    r = look(EX["Copier lease"], TODAY)
    assert (r["start"], r["end"], str(r["every"]), str(r["notice"])) == (date(2024, 6, 15), date(2027, 6, 15), "1 year", "90 days")
    assert r["last_day"] == date(2027, 3, 16) and not r["too_late"]


def test_written_end_too_late():
    r = look(EX["Cleaning contract"], TODAY)
    assert r["end"] == date(2027, 2, 28) and r["end_how"] == "written" and str(r["notice"]) == "2 months"
    assert r["last_day"] == date(2026, 12, 28) and r["too_late"] and r["next_last_day"] == date(2027, 6, 28)
    assert "Too late" in answer(r, TODAY)


def test_first_term_and_renewal_in_one_sentence():
    r = look(EX["Booking software"], TODAY)
    assert r["end"] == date(2027, 1, 20) and str(r["every"]) == "1 year" and r["next_last_day"] == date(2027, 12, 20)


def test_long_past_contract_uses_the_running_term():
    r = look(EX["Copier lease"], date(2031, 1, 1))
    assert r["term_end"] == date(2031, 6, 15) and r["last_day"] == date(2031, 3, 16)


def test_no_end():
    r = look(EX["Courier agreement"], TODAY)
    assert r["end"] is None and r["end_how"] == "open" and r["last_day"] is None


def test_traps():
    """Unless sooner terminated is not open-ended, a duty that outlives the contract is not its term, and an option is not a renewal."""
    base = 'This Agreement is made as of May 1, 2020 (the "Effective Date") between A Co and B Co. '
    assert read(base + "The term of this Agreement shall commence on the Effective Date and, unless sooner terminated, shall expire on April 30, 2023.")["end"] == date(2023, 4, 30)
    r = read(base + "During the term of this Agreement and for a period of five (5) years thereafter, each party keeps secrets. The term of this Agreement is two (2) years from the Effective Date. The Buyer may renew this Agreement for one (1) year by written notice.")
    assert r["end"] == date(2022, 5, 1) and not r["renews"]
    assert read(base + "This Agreement shall continue until the fourth (4th) anniversary of the Effective Date.")["end"] == date(2024, 5, 1)


# 4. sentences and doubts are shown
def test_sentences_come_from_the_text():
    for t in EX.values():
        r = read(t)
        for k in ("end_sentence", "renew_sentence", "notice_sentence"):
            assert r[k] is None or r[k] in " ".join(t.split())


def test_doubts_are_said():
    r = read('This Agreement is made as of May 1, 2020 (the "Effective Date"). The term of this Agreement shall continue for three (3) years after the Launch Date.')
    assert any("event" in c for c in r["check"])
    assert read(EX["Copier lease"])["check"] == []


def test_page_footers_are_ignored():
    assert not dates(" ".join(sentences("The term is long.\n\nSource: SOME CO, 10-K/A, 2/8/2017\n\nThe end.")))


# 5. calendar file and command line
def test_calendar_file(tmp_path, capsys):
    f = tmp_path / "x.ics"
    assert main(["read", str(ROOT / "examples/copier-lease.txt"), "--today", "2026-12-31", "--ics", str(f)]) == 0
    raw = f.read_bytes()
    assert all(len(x) <= 75 for x in raw.split(b"\r\n")) and raw.count(b"BEGIN:VEVENT") == 2 and b"DTSTART;VALUE=DATE:20270316" in raw and b"TRIGGER:-P30D" in raw
    assert "ninety (90) days before the end" in raw.decode().replace("\r\n ", "")
    assert "not legal advice" in capsys.readouterr().out


def test_command_line_and_bad_input(tmp_path, capsys):
    assert main(["read", str(ROOT / "examples/copier-lease.txt"), "--today", "2026-12-31", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["last_day"] == "2027-03-16"
    f = tmp_path / "x"
    for raw in (b"", b"hello there", bytes(range(256))):
        f.write_bytes(raw)
        assert main(["read", str(f)]) == 2
    assert main(["read", str(tmp_path / "none")]) == 2


# 6. demo and published numbers
def test_demo_page_is_self_contained(tmp_path, monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: pytest.fail("network used"))
    out = tmp_path / "x/index.html"
    assert main(["demo", "--out", str(out)]) == 0
    page = out.read_text()
    assert "http" not in page and "<script" not in page and page.count('class="c"') == 4


def test_numbers_in_the_readme():
    s, readme = json.loads((HERE / "results.json").read_text())["score"], (ROOT / "README.md").read_text()
    for part, keys in {"dated": ("right", "simple_right"), "notice": ("right", "simple_right"), "both": ("right", "simple_right"), "renewal": ("right",)}.items():
        for k in keys:
            assert f"{s[part][k]} of {s[part]['contracts']}" in readme, (part, k)
    assert f"{s['dated']['no_doubt_right']} of {s['dated']['no_doubt']}" in readme


@pytest.mark.skipif(not (ROOT / "data/zip").exists(), reason="data not downloaded")
def test_no_company_on_both_sides():
    sys.path.insert(0, str(ROOT / "scripts"))
    from load import contracts
    side = {}
    for c in contracts():
        assert side.setdefault(c["company"], c["side"]) == c["side"]


def test_no_outside_packages():
    assert re.search(r"^dependencies = \[\]$", (ROOT / "pyproject.toml").read_text(), re.M)
