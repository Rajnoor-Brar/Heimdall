# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** rounds 02 and 05a are closed (their commits in `git log`, `paper.py` gone, `metrics.glyph` present); the counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 02, 05a.

## Log
- **0.1 done.** Rounds 02 and 05a implemented, each waiting for review (stage 4): taken as closed for this round, as round 05a took round 04 (the developer's order: continue through the rounds). `paper.py` is gone; `metrics.glyph` is at `metrics.py:103`. `tests/runner -m 'not slow'` at `9690dd5`: **2537 passed, 2 failed, 11 skipped**; the two are the known ones, `test_docs.py`'s `test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` (`scorecmd.py`) and `test_the_rank_table_is_the_runners`.
