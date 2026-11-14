# Phase 0 · Baseline

### Step 0.1 · The suite; the pages hashed (S)
- **Acceptance:** the fast suite's counts and any failing test, in this log; R1's `before.sha256` written (the fixture Run drawn by root and mpl into `forge/scratch/07/before/`), and its count of PNGs and their backends in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** none.

## Log
- **0.1 done.** Fast suite at `e9fe4c5`'s code (round 06's 4.2 run, nothing changed since): **2482 passed, 2 failed, 11 skipped**; the two: `test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` and `::test_the_rank_table_is_the_runners`. R1: a script in the session's scratchpad (`r1_draw.py <name>`: `conftest`'s scratch roots, then `test_plot_stage`'s fixture Run, lepton × pdf on the legacy mini YODAs, `[plot] backend = ["root", "mpl"]`, png, data on d01, `d04` logy, and two band figures: `envelope` (d01, `band = ["pdf"]`) and `errband` (d02, `curves.errors = "band"`)) drew **68 PNGs, 34 root and 34 mpl**, 0 failed, into `forge/scratch/07/before/`, their sha256 in `forge/scratch/07/before.sha256`. The pages with a band are d01's and d02's, each lepton, both backends: 8.
