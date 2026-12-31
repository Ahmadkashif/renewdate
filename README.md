# renewdate

Many contracts renew by themselves unless you say no in time. renewdate reads a contract, works out the last day to cancel, and shows the sentences behind it.

**This is a reading aid, not legal advice.** It misses or misreads a good share of contracts, so check each date against the quoted sentence.

![Four made-up contracts, each with a calendar leaf that shows the last day to cancel and the sentences behind it](demo/screenshot.png)

## Quick start

```sh
uv sync
uv run renewdate demo                                   # made-up contracts, writes demo/index.html
uv run renewdate read examples/copier-lease.txt --ics lease.ics
```

```
Last day to cancel: 16 March 2027 (75 days left)
start: 15 June 2024 (the stated effective date)
first end: 15 June 2027 (start plus 3 years)
  "2. Term. This Agreement shall commence on the Effective Date and continue for an initial term of three (3) years."
```

Input is plain text. The `.ics` file opens in common calendar apps and has a reminder 30 days before the last day.

## How it works

1. It finds every date and every length of time, such as "ninety (90) days".
2. It scores the sentences that hold one, to find the one that sets the length of the contract.
3. It takes the written end date, or adds the length to the start date.
4. It looks for automatic renewal and for the notice that stops it, then counts back.
5. It lists its doubts, such as a start date that depends on a launch.

No language model runs. These are written rules in plain Python, with no packages.

When the end is counted from a start date, a three-year term from 15 June can be read as ending on 14 or 15 June. renewdate counts back from the earlier day.

## Results

CUAD holds 510 real contracts with answers marked by lawyers. 503 could be matched to their text. Before I wrote any rule, 198 contracts from 175 companies were set aside. renewdate was given each whole contract.

| | Simple rule | renewdate |
|---|---|---|
| End date right, within a day | 44 of 97 (45%) | **65 of 97 (67%)** |
| Notice period right | 20 of 36 (56%) | **26 of 36 (72%)** |
| Both right, so the first last day to cancel is right | 8 of 29 (28%) | **17 of 29 (59%)** |

- The simple rule takes the first sentence about the term and uses its last date, or adds its first length to the first date in the contract. For notice it takes the last length in the first sentence with "renew" and "notice".
- The end date was wrong for 15 of the 97, and missing for 17.
- When it listed no doubts, 58 of 67 end dates were right (87%).
- The renewal length was right for 33 of 48, and not found for the other 15.
- Drawing whole companies again, the lead on end dates is likely 12 to 31 points. The lead on notice periods could be anywhere from 0 to 35 points, because there are only 36.

On the contracts used to write the rules, 117 of 142 end dates were right (82%). The drop to 67% shows that the rules fit those contracts better than new ones.

The set-aside contracts were scored more than once. The first try stopped on an impossible date before it gave any score, and I fixed that. Then the demo showed a renewal length cut in half, so I fixed how renewals are read and scored renewal length too. The other numbers did not change.

## Limits

- It gave an end date for 10 of the 65 contracts where the lawyers had marked none. Some of those do state a length, but no start date.
- Of 27 contracts with no end, it recognised 14.
- Extra conditions, such as notice by post or to a certain address, are not read.
- Business days leave out weekends but not public holidays.
- Dates such as 7/11/06 are read the American way, month first.
- The test contracts are from US company filings. Other contracts may be worded differently.

## Data

CUAD v1 by The Atticus Project, CC BY 4.0. None of it is in this repo. See [DATA_LICENSES.md](DATA_LICENSES.md). To repeat the measurements: `uv run python scripts/fetch.py`, then `scripts/final.py`.

MIT licence for the code.
