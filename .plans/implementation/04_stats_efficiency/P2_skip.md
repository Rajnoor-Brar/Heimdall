# Phase 2 · Skipping a set whose numbers' inputs have not changed

Verified when: every row of [Functional P2](../../design_plans/04_stats_efficiency/Functional.md)'s table holds on a fixture Run drawn with Paint, and the round's suite matches its baseline.

### Step 2.0 · Baseline (XS)
- **Acceptance:** the fast suite's counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** 1.4.

### Step 2.1 · The stamp (S)
- **Acceptance:** R1, R4. `statstable.stamp_of(pages, errand, set_) -> str` and `statstable.CODE_FILES`. After a drawing that measures, each set has `inputs.sha256`, written last (R2). Equal inputs give equal stamps; each input changed in turn (a page's `stats.json`, `[stats]`, `[ranking]`, the set's own ranking, the formats, a code file) changes it.
- **Files:** `framework/runner/statstable.py`, `framework/runner/plot.py` (`_tables` `:1897`); `tests/runner/test_statstable.py`.
- **Test seam:** `stamp_of` on real `stats.json` files written in scratch; `CODE` with `CODE_FILES` monkeypatched to scratch files for the code case.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_statstable.py -k stamp`
- **Blocked by:** 2.0.

### Step 2.2 · The skip, `--restat`, `--stats-only` (S)
- **Acceptance:** R2, R3, R5, R6. On the fixture Run: a title-only change keeps `statistics.csv`, the sidecar, the bar graphs and the summary byte for byte and prints the line; a touched member YODA remeasures; `--restat` remeasures; `--stats-only` remeasures. The skip is per set.
- **Files:** `framework/runner/plot.py` (`_tables`, `measure`, `_measure`), `framework/runner/cli.py` (`--restat`, `NOT_PREFERENCES`, `cmd_stats`'s `force=True`); `tests/integration/test_plot_stage.py`.
- **Test seam:** real drawings with Paint: draw; change a title in the Run's `plot.toml`; draw; compare sha256; then each other row.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k unchanged`
- **Blocked by:** 2.1.

### Step 2.3 · The live doc, the full suite, the report (XS) ⏸
- **Acceptance:** `docs/live/plot-command.md` gains the stamp's inputs, R2's line, R3, R5, with `heimdall docs` regenerating the reference for `--restat`; the fast suite, then the slow suite alone, against 2.0; Progress current; the report says what holds and that the fixes and the store wait for the developer's reading of `Profile.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Files:** `docs/live/plot-command.md`, `docs/reference/`.
- **Blocked by:** 2.2.

## Log
- **2.0 done.** Phase 1 is blocked (1.1, Implementation_Issues), and the stop rule sends the round on to phase 2; 2.0's "blocked by 1.4" was order only (the plan: so the profile measures today's code, which it now cannot). Baseline: `tests/runner -m 'not slow'` at `743e0c1`, run for round 03b's 5.5 (no code changed since; `b505365` changed plan files only): **2448 passed, 2 failed, 11 skipped**; the two: `test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` and `::test_the_rank_table_is_the_runners`, both before round 03b. Slow suite then: 60 passed, 2 xfailed.
- **2.1 done.** `statstable.CODE_FILES`, `code_files()`, `code_hash()` (cached), `STAMP` and `stamp_of(pages, errand, set_, formats, measured=None)`; `plot._tables` computes the stamp before `write_set` and writes `statistics/<set>/inputs.sha256` after it, when the set had rows. Tests: `tests/runner/test_statstable.py -k stamp` (3 passed: equal inputs, each of six inputs changed in turn, code through a monkeypatched `CODE_FILES` and `heimdall_root`, every pattern has a file); `test_plot_stage.py::test_statistics_are_a_table…` now asserts the stamp is the folder's newest file (with `stats_only`, `no_stats`: 3 passed). Old code: `AttributeError: module 'runner.statstable' has no attribute 'stamp_of'`.
- **2.2 done.** `plot._tables(…, force=False)`: per set, the stamp from the inputs; equal to `inputs.sha256` (and `statistics.csv` there) and not forced: `stats: <set>: unchanged since <stamp's mtime>: kept`, the folder untouched; else cleared, measured, stamped. `force` from `draw`/`_draw_stage`/`_draw` and `measure`/`_measure`; `cli.draw_document(force=)`: `cmd_stats` passes `True` (R3), `plot_here` and `--style-sync --replot` pass `args.restat`. `--restat` on `heimdall plot`, in `NOT_PREFERENCES` as a mode; `docs/reference/commands.md` regenerated (its test fails without). Metric figures drawn as before (R5); a set with no stamp is measured (R6). Tests: `test_plot_stage.py -k unchanged` (1 passed, 60 s: a title alone keeps statistics/ byte for byte and says the line; `--restat` and `--stats-only` measure; a member's YODA swapped measures and changes the stamp), `test_rank_cli.py::test_restat_is_a_plot_mode_and_will_not_mix_with_no_stats`; `test_rank_cli`, `test_flags`, `test_docs`: the two baseline failures only. Old code: `SystemExit: 2` (no `--restat`) and `AssertionError: assert ('stats: totality: unchanged since … kept' in …`.
- **2.3 done ⏸.** The live doc is a new page, `docs/live/stats-kept.md` (id `live-stats-kept`: the stamp's inputs, R2's line, R3, R5, R6; V353–V355), not `plot-command.md`: that page is at 11568 of its 12000 bytes (Implementation_Notes). `docs/MAP.md` regenerated; `reference/commands.md` went with 2.2. `test_snapshot.py`'s fake `plot.draw` gained `force=False`: the fast suite found it, `TypeError: … draw() got an unexpected keyword argument 'force'`; a fake has the real signature. Fast suite (`tests/runner -m 'not slow'`): **2455 passed, 3 failed, 11 skipped** before the fake was fixed, the third that `TypeError`; `test_snapshot.py` alone after: 25 passed. So: the two baseline failures only, and 2448 → 2456 passed: the 4 new fast tests (3 stamp, 1 `--restat`), the 4 checks `test_docs.py` makes of the new live page, and no other change (the fixed test passed before). Slow suite alone: **60 passed, 2 xfailed** (25 min), as the baseline.

## Round report
- **Holds:** Functional P2's table, on the fixture Run drawn with Paint (`test_plot_stage.py -k unchanged`): a title alone keeps `statistics/<set>/` byte for byte and says `stats: totality: unchanged since <time>: kept`; a member's YODA with other numbers measures again and changes the stamp; `--restat` measures; `--stats-only` measures. The skip is per set; a set with no stamp is measured; the metric figures are drawn as before. The suites match the baseline.
- **Not done:** phase 1, the profile (1.1–1.4), is blocked: the copied plot cache's page configs name the work dir's absolute paths (Implementation_Issues), and unblocking is the developer's choice of the two ways named there. So the fixes (P3) and the store (P4), which the plan leaves to a later round planned from `Profile.md`, wait for the profile, which waits for that decision. Phase 2 was done first by the stop rule; its saving is unmeasured until the profile runs.
- **Off-plan:** `stamp_of` takes the formats and a `measured` test; `--restat` with `--no-stats` is refused; a kept set's rows count in `_tables`' return; the live page is a new one (Implementation_Notes).
- **For the review:** whether the stamp should also hash the page configs' statistics keys (`normalise`, `min_entries`, …): today they reach the stamp only through the `stats.json` Paint writes from them, which is the design's point (V353), but a key that changes what Paint measures without changing its output file is not caught by anything else.
