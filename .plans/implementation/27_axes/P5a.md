# P5a · Axes: items 1, 5, 7, 8

From [design plan 16's P5](../../design_plans/16_mpl_only/P5_expansion.md), moved here 2026-11-30 (this file owns these steps now). Shared rules: [mpl_common.md](../mpl_common.md). New keys go into `framework/plot/style/base.toml` (a look key) or `framework/schema/run.toml` (what is drawn), the explain pages, and `tests/runner/test_style_read.py`.


### P5a.1 Edge labels inside the frame, item 1 (S)
- **Acceptance:**
  - `axes.edge_labels = "inside" | "centred" | "drop"`, default `inside`. A tick label whose tick lies on a pad's edge is aligned into its pad: the main pad's lowest y label `va="bottom"` (resting on the edge), the ratio pad's highest `va="top"`, the leftmost x label `ha="left"` where `ticks_all_sides` would crowd it.
  - `_below_joint` (`backend.py:487`), which drops the label today, is replaced.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k edge_labels`: the label's window extent lies within its pad, for a joined and an apart ratio pad.
- **Files:** `framework/plot/mpl/backend.py`, `framework/plot/style/base.toml`.
- **Seam:** the drawn label's extent.
- **Blocked by:** P4.
- **Log:** 2026-12-02: done in `9abeb93`. `test_mpl_drawing -k edge_labels`: 3 passed; they fail on the old code.

### P5a.2 Grids per axis and pad, item 5 (S)
- **Acceptance:**
  - `axes.x.grid`, `axes.y.grid`, `ratio.grid` (each `none | major | both`), with `[axes.grid_look] major = {colour, alpha, width, style}` and the same for `minor`, drawn by 3.11's separate major and minor grid rcParams.
  - `axes.grid` remains, as the default of all three.
  - `ratio.unity = true` draws the line at 1.
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k grid` (gridlines present per axis, with their colours).
- **Files:** `backend.py:552-578`, `base.toml`.
- **Seam:** the axes' gridline artists.
- **Blocked by:** P4.
- **Log:** 2026-12-02: done in `9abeb93`. `test_mpl_drawing -k grid`: passed; fails on the old code. `test_style_read`'s rows for each key pass.

### P5a.3 Categorical axes, item 7 (M)
- **Acceptance:**
  - A `BinnedHisto<s>` (or an Estimate with a string axis) loads as a `Series` with `lo, hi = i − ½, i + ½` and `categories`.
  - `axes.x.categories = ["…", …]` names a numeric object's bins in order, and is refused when the count differs.
  - mpl puts a tick per category with its name (rotated past `axes.x.category_rotation`, default auto: 0, or 45 when names collide). Log x, `x_range` by number and `x_gutter` are refused on it. Ratio and statistics work per bin; data aligns by category name.
- **Check:** `PYT tests/runner/test_engine_load.py -k categor tests/runner/test_mpl_drawing.py -k categor`.
- **Files:** `engine/load.py`, `engine/series.py`, `engine/transform.py` (`align_to` by name), `backend.py`, `run.toml`, `plot_checks.py`.
- **Seam:** a fixture YODA with a string axis → its page and its statistics.
- **Blocked by:** P5a.1.
- **Log:** 2026-12-02: done in `9abeb93`. `test_engine_load -k categor`, `test_engine_page -k categor`, `test_mpl_drawing -k categor`: 9 passed; all fail on the old code.

### P5a.4 Integer axes: where a value's bin sits, item 8 (S, Q13)
- **Acceptance:**
  - A discrete integer axis (`BinnedHisto<i>`, or an Estimate with an int axis) loads with each value *n* as one bin. `axes.x.integer = "centre" | "left" | "right"` (default `centre`) says the area it fills: [n−½, n+½), [n, n+1) or (n−1, n]. Ticks sit on integers (`MaxNLocator(integer=True)`).
  - It is drawing only (answered 2026-11-30). Every bin's width is 1 under each rule, so areas, ratios and statistics are the same under all three. Sources on one page align by their integer values, never by drawn edges.
  - A numeric (continuous) object is untouched: its edges already say where its bins are.
- **Check:** `PYT tests/runner/test_engine_load.py -k integer tests/runner/test_mpl_drawing.py -k integer`. The three rules draw at the three spans, and `statistics.csv` is identical across them.
- **Files:** `engine/load.py`, `engine/series.py`, `backend.py`, `base.toml`.
- **Seam:** a fixture int-axis YODA, drawn three ways, measured once.
- **Blocked by:** P5a.3.
- **Log:** 2026-12-02: done in `9abeb93`. `test_engine_load -k integer`, `test_mpl_drawing -k integer`: passed, `stats.json` the same under all three rules; they fail on the old code.
