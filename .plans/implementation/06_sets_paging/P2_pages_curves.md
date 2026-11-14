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
- **2.1 done.** R3: `set_cells` adds the sources of the derived axes a set names to `named` (`sweep.derived_sources`), so the source is not `loose` and pages nothing by itself. R6: a cell's labelling axes pass through `sweep.derived_shown`: a source whose derived axes the set names is shown as those of them that vary on the page, else as itself. The label itself needed no change: `plot._curve_label` reads a member's `values`, which hold the derived indices since 1.1. Plan time: `plot.check_figures` builds `derived.axes` from the errand's `[plot]` and checks sets with those quantities and `derived.extended` values (a config's points never hold a derived index); `plotdoc.with_derived` uses `derived.extended` too. 1.1's `--style-sync` test now syncs a set paged by `beam1` as well. Tests: `test_sweeps.py -k derived` (2: R3 on the fixture's `energies`, `e5_MSTW08lo` … with no page by `energies` and nothing said; R6 on three energies sharing parts); `test_plot_stage.py -k derived` alone (2 passed, 20 s): `pages = { beam_e }, curves = { beam_p }` against explicit sets `e18`, `e5` on a 2 × 2 grid of energies: equal page documents once `by_e/root/<cell>` and `<set>/root` are taken out, equal PNG sha256, labels `#it{E}_{#it{p}} = 275 GeV` (ROOT's form). Old code: `assert ['e5_MSTW08lo_5x41' …] == ['e5_MSTW08lo' …]`; the drawing: `a set names beam_e, which no point of the configuration sets`.
