"""Join the CUAD contract texts with the lawyers' answers, and set 40% of the companies aside."""
import csv
import hashlib
import json
import re
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
COLUMNS = {"signed": "Agreement Date", "start": "Effective Date", "end": "Expiration Date", "renewal": "Renewal Term", "notice": "Notice Period To Terminate Renewal"}


def tidy(name):
    return re.sub(r"\W", "", re.sub(r"\.pdf'?$", "", name.strip(), flags=re.I)).lower()


def company(name):
    """The filer: the part of the file name before the date or dash."""
    return re.sub(r"[^a-z]", "", re.split(r"[_ ]\d|_| - ", name)[0].lower())[:12]


def contracts():
    texts = {tidy(d["title"]): d["paragraphs"][0]["context"] for d in json.loads((DATA / "zip/CUADv1.json").read_text())["data"]}
    out = []
    for r in csv.DictReader(open(DATA / "master_clauses.csv", encoding="utf-8-sig")):
        text = texts.get(tidy(r["Filename"]))
        if text is None:
            continue
        who = company(r["Filename"])
        row = {"name": r["Filename"], "company": who, "text": text, "side": "final" if int(hashlib.sha256(who.encode()).hexdigest(), 16) % 100 < 40 else "design"}
        for k, c in COLUMNS.items():
            row[k] = r[next(x for x in r if x.replace(" ", "") == (c + "-Answer").replace(" ", ""))].strip()
            row[k + "_clause"] = r[c]
        out.append(row)
    return out
