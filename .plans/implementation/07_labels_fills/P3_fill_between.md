# Phase 3 · `fill_between`

Verified when: a scale envelope from two named curves is drawn in the main frame and the ratio pad by both backends; a filter matching zero or two curves, and binnings that differ, are refused.

### Step 3.1 · Resolved per page (S)
- **Acceptance:** R5; the page document's `fill_between` holds curve indices, colour, alpha, label.
- **Files:** `framework/runner/plot.py` (where `reference` is resolved), the schema's page keys (`framework/schema/run.toml`); `tests/runner/test_plot.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py -k fill_between`
- **Blocked by:** 2.2.

### Step 3.2 · Drawn by both backends, in both pads (M)
- **Acceptance:** Design P3's drawing, R6, R7; the legend's box for a `label`; against R1, no other page changed.
- **Files:** `src/Apps/Paint/Draw.hh`, `Page.hh`; `framework/plot/mpl/backend.py`; `docs/live/titles-fills.md`; the integration tests.
- **Check:** `make -n`, build Paint; alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_paint.py tests/integration/test_plot_stage.py -k fill_between`
- **Blocked by:** 3.1.

## Log
