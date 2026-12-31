# Data used

**CUAD v1, the Contract Understanding Atticus Dataset**, by The Atticus Project. Record: https://zenodo.org/records/4595826

- Licence: the record's licence field says "cc-by-4.0". Licence text: https://creativecommons.org/licenses/by/4.0/
- Files used, fetched on 2026-12-31 as plain downloads:
  - contract texts: https://raw.githubusercontent.com/TheAtticusProject/cuad/main/data.zip
  - lawyers' answers: https://huggingface.co/datasets/theatticusproject/cuad (`CUAD_v1/master_clauses.csv`)
- In this repo: none of it. `src/renewdate/data/results.json` holds only counts and scores.

`src/renewdate/data/example.json` and `examples/copier-lease.txt` are made up, and have the same MIT licence as the code.
