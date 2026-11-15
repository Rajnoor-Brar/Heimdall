# Implementation notes

Each decision made off the plan: its date, step, why and where.
- **2026-11-15 · 5.1 · The trim's formula is the code's, not Wording's.** Wording §4 gives `g = ⌊α n⌋ if n ≥ trim_min, else 0`; `means.trim_count` (`means.py:210-212`) is `0` for n ≤ 2, n < trim_min or α = 0, else `max(1, ⌊α n⌋)`. The record says the code's: `g = max(1, ⌊α n⌋) when n ≥ 3, n ≥ trim_min and α > 0; else g = 0`. The trim's own note already said "at least one".
- **2026-11-15 · 5.1 · The summary's test is in `test_statstable.py`,** beside the summary's other `.tex` tests (it calls `write_set` and its page helper), not `test_report_build.py`, which holds the report's.
- **2026-11-15 · 5.1 · A formula is set after its choice's sentence, before the cost's "Worked" line;** in a report, after its stage's paragraph, since the report joins a stage's sentences into one.
