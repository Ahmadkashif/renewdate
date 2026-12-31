# Status: done

- **Tests:** `31 passed in 0.35s` (`uv run pytest`). One of them needs the downloaded data and is skipped without it.
- **Demo:** `uv run renewdate demo` (offline, under a second, writes `demo/index.html` and `demo/copier-lease.ics`)

| Criterion | Evidence |
|---|---|
| 1. Dates and lengths | `test_dates`, `test_impossible_dates_are_skipped`, `test_lengths`, `test_day_of_the_month_is_not_a_length` |
| 2. Arithmetic | `test_arithmetic`, `test_terms_do_not_drift` |
| 3. Whole contracts | `test_counted_end_and_last_day`, `test_written_end_too_late`, `test_first_term_and_renewal_in_one_sentence`, `test_no_end`, `test_traps` |
| 4. Sentences and doubts | `test_sentences_come_from_the_text`, `test_doubts_are_said` |
| 5. Calendar file | `test_calendar_file` |
| 6. Demo and measurement | `test_demo_page_is_self_contained`, `scripts/final.py`, `src/renewdate/data/results.json`, `test_no_company_on_both_sides` |

## Known gaps

- A third of end dates in unseen contracts are wrong or missing (32 of 97).
- Plain text only: no PDF or scans.
