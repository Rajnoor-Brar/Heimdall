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
- **3.1 done.** `[plot.fill_between]` in the schema (a page key: a list of tables); `plot.check_fill_between` at plan time in `plot.validate`, for `[plot]`'s, each set's (`spec.keys`) and each figure's: keys (`FILL_BETWEEN_KEYS`), `from` and `to` as filters (`sweep._filter_shape`, `sweep.resolve`, imported as `filter_values`, since `plot` has a `resolve` of its own), `colour` (and `#rrggbb` when mpl draws), `alpha` in [0, 1], `label` text. `plot.fill_between_of` in `pages`, as each defined page's document is written (the most specific list, `chosen`): each filter must match exactly one of the page's folded curves (`values_of`), else `<page>: fill_between[k].from matches N curve(s) of the page, not one`; the two curves' edges are read from their YODAs' text (`hepfiles.edges`) and compared by `hepfiles.first_difference`, which the merge's check (`plot/figures/curves.py`) now uses too; the document gets `fill_between = [{from, to, colour, alpha, label}]`, the label filled and canonical as page text. Tests (`test_plot.py -k fill_between`, 12): resolution with a filled label, a glob and a list; no match and two; binnings differing at edge 2; eight plan-time refusals across `[plot]`, a set, a figure and mpl. Old code: `unknown key 'fill_between'` and `no attribute 'fill_between_of'`, 12 failed. The fast suite: 2654 passed, the two baseline failures. Schema, reference and the live doc (V368).
