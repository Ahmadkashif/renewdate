"""Score the 40% of companies set aside, once. Writes src/renewdate/data/results.json."""
import json
import random
import sys
from collections import defaultdict

sys.path[:0] = ["scripts"]
from score import rows, tally

R = rows("final")
by = defaultdict(list)
for r in R:
    by[r["company"]].append(r)
rnd = random.Random(1)
draws = [tally([r for c in rnd.choices(list(by), k=len(by)) for r in by[c]]) for _ in range(1000)]


def span(f):
    v = sorted(f(d) for d in draws)
    return [round(v[25], 4), round(v[974], 4)]


share = lambda part, k, of="contracts": span(lambda d: d[part][k] / d[part][of])
out = {"contracts": len(R), "companies": len(by), "score": tally(R),
       "ranges": {"end": share("dated", "right"), "end_simple": share("dated", "simple_right"), "end_lead": span(lambda d: (d["dated"]["right"] - d["dated"]["simple_right"]) / d["dated"]["contracts"]),
                  "no_doubt": share("dated", "no_doubt_right", "no_doubt"), "notice": share("notice", "right"), "notice_lead": span(lambda d: (d["notice"]["right"] - d["notice"]["simple_right"]) / d["notice"]["contracts"]), "both": share("both", "right")}}
open("src/renewdate/data/results.json", "w").write(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
