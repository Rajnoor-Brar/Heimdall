# Phase 2 · Pages and curves by a derived axis

Verified when: a set with `pages = { beam1 = "all" }, curves = { beam2 = "all" }` draws the same pages as the explicit sets that list the energies a page, file for file but for the folder, its curves labelled by the derived axis.

### Step 2.1 · R3 and R6 (S)
- **Acceptance:**
  - R3: the source of a named derived axis does not page by itself.
  - R6: on a page, curves read by the derived axis that varies there.
  - On the fixture, the derived set and the explicit sets (one a beam value) give page documents (`<page>.toml`, Paint's input) equal once the folder is taken out of each path, and PNGs of equal sha256.
- **Files:** `framework/runner/sweep.py` (`set_cells` `:663`, near `:720`), `framework/runner/plot.py` (where the set's curve axes give the curve label, `:958-967`); `docs/live/derived-axes.md`; `tests/runner/test_sweeps.py`, `tests/integration/test_plot_stage.py`.
- **Test seam:** `sweep.set_cells` with real plot-document members for R3; a real drawing of both forms with Paint for the file-for-file check.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_sweeps.py -k derived`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k derived`
- **Blocked by:** 1.1.

## Log
