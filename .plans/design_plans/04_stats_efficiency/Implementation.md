# 04 · Implementation method

## P1 · The profile (a measurement session, no code)

### Step 1.1 · Copy, baseline, confirm the copy is self-contained (S)
- **Acceptance:** the copy is in `forge/scratch/stats-profile/`; no file in it names the work dir's path; the baseline's sha256 list is saved beside it.
- **Command:** `cp -rL`, then `grep -rl "$WORK" ~/Himinbjorg/forge/scratch/stats-profile/ | head` prints nothing.
- **Blocked by:** none.

### Step 1.2 · Time by stage, cProfile, Paint alone (S)
- **Acceptance:** [Functional](Functional.md) P1 items 2–4 are filled in `Profile.md`.
- **Commands:** as in [Design](Design.md) P1 §4, each under `taskset -c 0-5 nice -n 10`.
- **Blocked by:** 1.1.

### Step 1.3 · The store's hit rate (XS)
- **Acceptance:** item 5 is filled, from a short numpy script kept in the scratchpad, not in the repo.
- **Blocked by:** 1.1.

### Step 1.4 · The ranked fixes, and stop (XS)
- **Acceptance:** item 6 is written. The baseline is unchanged. The session stops for the developer's OK.
- **Blocked by:** 1.2, 1.3.

## P2 · The skip (code)

### Step 2.1 · The stamp, written after a measurement (S)
- **Acceptance:** after a drawing that measures, each set has `inputs.sha256`. A drawing stopped during a set's measurement leaves that set with no stamp.
- **Files:** `framework/runner/plot.py` (`_tables` at `:1895`), `framework/runner/statstable.py` (a `stamp_of(pages, errand, set_)` helper).
- **Test seam:** `tests/runner/test_statstable.py` (the stamp's inputs: equal for equal inputs, changed by each input in turn); a fake page's `stats.json` is a real file.
- **Check:** `pytest tests/runner/test_statstable.py -q -k stamp`
- **Blocked by:** none.

### Step 2.2 · The skip, and `--restat` (S)
- **Acceptance:** each row of [Functional](Functional.md) P2's table holds on the fixture Run: a title-only change is kept; a touched YODA remeasures; `--restat` remeasures; `--stats-only` always measures.
- **Files:** `plot.py` (`_tables`), `cli.py` (the `--restat` flag on the plot parser; listed in `NOT_PREFERENCES` as a mode).
- **Test seam:** `tests/integration/test_plot_stage.py` (real drawings: draw, change a title, draw again, compare sha256 of `statistics/`).
- **Check:** `pytest tests/integration/test_plot_stage.py -q -k unchanged`
- **Blocked by:** 2.1.
- **Live doc:** `docs/live/plot-command.md` (shared with 03): the stamp's inputs and the two lines it prints.

## P3, P4

Planned once P1 reports. Each fix becomes a step of its own, with its measured saving in its acceptance.
