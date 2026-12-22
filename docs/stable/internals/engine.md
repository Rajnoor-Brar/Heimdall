---
id: engine
summary: the plot engine inside: a page's numbers from its YODA inputs, in Paint's order; its files, its loading, heat maps; what is load-bearing
code: framework/painter/engine/__init__.py, framework/painter/engine/page.py, framework/painter/engine/load.py, framework/painter/engine/transform.py, framework/painter/engine/ranges.py, framework/painter/engine/ratio.py, framework/painter/engine/stats.py, framework/painter/engine/legend.py, framework/painter/engine/heat.py, framework/painter/engine/cmath.py, framework/plots/plot.py
---

# The plot engine

`framework/painter/engine/`, imported as `painter.engine`, computes a page's numbers as plain functions over numpy arrays: what Paint computed, ported number for number. Paint is gone; its rules are this code and `tests/golden/paint/`, Paint's frozen answers for 88 pages (`tests/painter/test_engine_*.py`). It imports the standard library, numpy, yoda (in the loader), `core.primitives.errors` and `core.primitives.hepfiles`, never matplotlib or ROOT (`test_imports`).

`page.numbers(page, reader)` takes a page (its `document` and its `style`) and gives a frozen `PageNumbers`: the curves, data and bands as drawn, `x`, `y`, `span`, `largest`, `voided`, `data_bins`, `data_x`, `x_tool`, `y_tool`, `legend`, `ratios`, `statistics`, `warnings` (returned, never printed) and `method`, each choice by name. [matplotlib draws them](plot-backends.md).

## A page, in this order

This order is load-bearing.

1. **Load** each curve, band member and the data by its `yoda` file and `path`, and a curve's `/RAW` twin when `raw` is given. A page names its inputs by YODA alone: no ROOT file is merged or converted for a page.
2. **Void** bins across the page: `void_empty` (zero in every curve), `min_entries` (fewer raw entries in any curve). Only when curves share one binning; otherwise a warning.
3. **Align** the data to the first curve's bins: its longest run whose edges are all MC edges. Otherwise dropped with a warning.
4. **Normalise:** with `normalise = "area"`, every curve and the data to unit area, Σ value × width over bins drawn.
5. **Envelope** each band's members.
6. **x range:** auto-range or the full range, then `x_gutter`: the span statistics are taken over. Then `x_range`'s explicit ends, which only show; then a logit x.
7. **y range:** `(1 + y_gutter) ×` the largest drawn value within x. On a log axis, that fraction of the decades shown. With no gutter, ROOT's choice for one histogram holding every value (`THistPainter`'s rule, ported). `y_range`'s explicit ends follow, then a logit y. An axis with an explicit end is refused when the ends leave no increasing range, or the minimum is ≤ 0 on a log axis; one without is never checked, so an empty log-y page still draws.
8. **Legend:** `auto` is mkhtml's rule, one of nine places; `best` is left to matplotlib and said `"best"`; a named place gives `""`.
9. **Statistics** over the span, for the page's own files: each curve against the reference (the data, else the first curve). A Run's numbers are not these: they are measured a curve at a time (below).
10. **Ratio:** each curve over the reference on the reference's bins (`ratio.weighted`): a reference bin the curve's bins cover exactly is their mean weighted by each one's inverse relative variance, `1/(err/y)²` (1 for a bin without an error or at zero), its error `sqrt(Σ (w·err)²) / Σ w`; one curve bin on one reference bin is that bin; any other bin is void. The division is YODA's `safeDiv`. The pad's window (`ratio.window`) is at least `ratio.range`, widened to each curve's ratios within `ratio.limits`.

**Arithmetic as Paint's.** Sums run in bin order in Python floats, and `cmath` gives C's `log10`, `pow` and `sqrt` (±inf, NaN where Python raises), so the answers equal Paint's rather than fall within a tolerance.

**Loading** (`load.series`): an Estimate1D's value (NaN as 0) and the mean of its total error's sizes; a Histo1D's sum of weights and √sumW2, not divided by width; a Scatter2D's points, `err` the mean of the low and high y errors, both kept in `err_lo` and `err_hi`. A `Reader` reads each file once, keyed by path and modification time.

## A heat map

`heat.py`: the page's one 2D object, its edges read from YODA (a Histo2D or an Estimate2D). Explicit ends that leave no range, or miss the object, are refused (`refusal`), x first; each axis shows its ends widened to the whole bins holding them, within the object (`PageNumbers.x`, `.y`). No ratio, data or voiding. Its `ranges.json` is `{"heatmap": true}`.

## A curve measured

`measure.measure(series, reference, lens)` measures one curve against its reference through a lens, with no page: the voids, the data aligned to the curve's edges, the normalisation and the window, in a page's order, then `stats.statistics`. So a number depends on the curve, its reference and the lens alone, never on what else a page holds (V547). `rebin = "nested"` also compares a finer reference, summed onto each curve bin it tiles; a reference bin no rule covers is counted in `left_out`, never interpolated. The stats stage's store calls it, a job a point ([plots-statistics](../guide/plots-statistics.md)).

## Its files

`to_ranges_json()` and `to_stats_json()` write `<page>.toml.ranges.json` and `.stats.json` beside each page document, field for field as Paint's, at its digits (`%.10g`; the measured bins `%.17g`). A number that is not finite is `null` in both. `to_ratio()` gives the ratio pad's numbers (what `--dump-ratio` printed).

## Who calls it

- **The plot stage** (`plot._computed`, in-process, one `Reader` a drawing): `Page.computed` holds the numbers and `Page.ranges` their `to_ranges()`; the files above are written. A page the engine refuses is said failed and not drawn.
- **The stats stage** (`plots/measure_job.py`, a job a point): `measure.measure` for each observable and lens. The engine's files are in the store's measurement key (`measures.CODE`) and the numbers' stamp, so a change to them measures again.
- **`heimdall u-res overlay`**, the same way ([overlay](../guide/overlay.md)).

The engine measures; `stats/` computes. A statistics row's totals (`area`, `area_err`, `ref_area`, `cmp_area`, `abs_area`, `chi2`, `ndf`) are the engine's; every metric, the five among the table's first columns too (`stats.table.REGISTRY_COLUMNS`), is the registry's, from the measured bins. The engine's ratio sums (`ratio_area`, `ratio_sum`, `ratio_width`) are written and read by no table.
