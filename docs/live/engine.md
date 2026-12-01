---
id: live-engine
summary: the numpy engine: a page's numbers (curves as drawn, ranges, legend place, ratios, statistics) as Paint computed them, for mpl, the one drawer
affects: paint, plot-backends
issue: none
---

# The engine (live)

## Now holds

- **`framework/plot/engine/`**, imported as `plot.engine`, computes what Paint computed for a page (Paint's sources are deleted, round 24 P3.6; the engine and its goldens hold its rules), in Paint's order: load → void → align → normalise → envelope → x range and gutter → the statistics' span → explicit x ends → logit x → y range → explicit y ends → logit y → legend → statistics → ratio.
- **`page.numbers(page, reader)`** takes a page (its `document`, the curves and data by YODA file and path, and its `style`) and gives a frozen `PageNumbers`: the curves, data and bands as drawn, `x`, `y`, `span`, `largest`, `voided`, `data_bins`, `data_x`, `x_tool`, `y_tool`, `legend`, `ratios`, `statistics`, `warnings` (Paint's words, returned, never printed) and `method`, each choice by name.
- **Its files:** `to_ranges_json()` and `to_stats_json()` write Paint's `ranges.json` and `stats.json` field for field, at Paint's digits (`%.10g`; the measured bins `%.17g`). A number that is not finite is `null` in both: Paint printed `-nan` in `ranges.json`, which is not JSON. `to_ratio()` is `--dump-ratio`.
- **Loading** (`load.series`) gives what App_yd2rt and Paint gave: an Estimate1D's value (NaN as 0) and the mean of its total error's sizes; a Histo1D's sum of weights and √sumW2, not divided by width; a Scatter2D's points, `err` the mean of the low and high y errors (Q20), both kept in `err_lo` and `err_hi`. A `Reader` reads each file once, keyed by path and modification time.
- **A heat map** (`heat.py`): its object's edges read from YODA (a Histo2D or an Estimate2D); explicit ends that leave no range, or miss the object, are refused in Paint's words (`heatmapRefusal`), x first; each axis shows its ends widened to the whole bins holding them, within the object (`PageNumbers.x`, `.y`), which mpl draws. Its `ranges.json` is still `{"heatmap": true}`. A metric page (`/statistic/…`) is read from its YODA like any page.
- **Nothing is merged into ROOT files or converted to ROOT for a page** (round 23 P2.6; round 24 P3.4 deleted the merge and the conversion). Old `.root` files are left where they are.
- **The legend:** `auto` is Paint's place; `best` is left to matplotlib and said `"best"`; a named place gives `""`.
- **Arithmetic as Paint's:** sums run in bin order in Python floats, and `cmath` gives C's `log10`, `pow` and `sqrt` (±inf, NaN where Python raises), so the answers equal Paint's.
- **Imports:** the standard library, numpy, yoda (in the loader), `runner.errors` and `runner.hepfiles`; never matplotlib or ROOT (`test_imports`).
- **A page as held names its inputs by YODA alone** (`Page.document`, V476): each curve's `yoda` file, `path` and `point`, its `raw` (the `/RAW` twin's YODA path), each band member's and the data's `yoda` and `path`; no ROOT name. The engine reads these, and the file on disk is the document as held ([drawing](drawing.md)).
- **The plot stage computes every page's numbers** (`plot._computed`, in-process, one `Reader` a drawing): `Page.computed` holds them, `Page.ranges` is their `to_ranges()`, and `<page>.toml.ranges.json` and `.stats.json` beside each document are the engine's. mpl draws them (`plot._draw`); a page the engine refuses is said failed and not drawn; legend.metric's numbers come from the engine's `stats.json`.
- **The stats stage measures with the engine** (`measure._measure` calls `plot._computed`): its pages' `stats.json` are the engine's, and no program is run to measure. A page the engine refuses "could not be read". `framework/plot/engine/*.py` is in the statistics' code hash (`statstable.CODE_FILES`), so every set is measured once more after this change, as expected.
- **mpl draws the engine's numbers** (`mpl/backend._page`): the curves, data and bands as the engine made them (voided, aligned, normalised, enveloped; `_Points` reads a series as a scatter, its errors below and above as loaded, a band curve's envelope), the axes' ranges and ROOT's choice (`_limits`), the ratio pad's window (`ratio.window`, Paint's `ratioRange`: each curve's weighted ratio inside x), and `auto`'s legend place. `best` is matplotlib's `loc="best"` (Q7). `mpl/transforms.py` is gone.
- **The engine measures, `stats/` computes** (I-148, V477): a statistics row's totals (`area`, `area_err`, `ref_area`, `cmp_area`, `abs_area`, `chi2`, `ndf`) are the engine's `stats.json`; every metric, the five among the table's first columns too (`stats.table.REGISTRY_COLUMNS`: `yield_weighted_abs_dev`, `yield_ratio`, `mean_bin_ratio`, `mean_abs_ratio_dev`, `chi2_ndf`), is the registry's, from the measured bins. A page without measured bins has NaN in them. The engine's ratio sums (`ratio_area`, `ratio_sum`, `ratio_width`) are written, as Paint's were, and read by no table.
- **Checked against** `tests/golden/paint/`: Paint's frozen answers for 88 pages (`tests/runner/test_engine_*.py`).

## Decisions

- **V470** The engine ports Paint, numbers and all; a number that changes is a later choice, never a porting slip (design 16). Its sums stay sequential, so its answers equal Paint's rather than fall within a tolerance.
- **V471** A non-finite number in the engine's `ranges.json` is `null`, where Paint printed `-nan`, which no JSON reader takes.
- **V473** mpl is the default backend, and nothing is converted to ROOT unless Paint draws (design 16 Q3). Paint stayed a backend until round 24 (V474).
- **V477** A metric has one source: `stats/`' registry, from the measured bins; the engine's totals are measurements beside them. Review C found the two within 1e-9. Gave up: a page with totals and no bins (none since round 23) has no ratios.
- **V472** mpl's ratio window is Paint's: each curve's ratio over the reference on the reference's bins (weighted), not the reference over itself, nor only bins whose edges match. The old rule could stop the window short of a curve and cut it off.

## Stable pages need

- `paint`: the engine computes what Paint did; Paint's sources are deleted, so its rules are the engine's code and `tests/golden/paint/`. `plot-backends`: mpl reads the engine from round 23 P2. `plot-backends` still names `framework/plot/mpl/transforms.py` in its `code:` and its text (the transforms, Paint's `ranges.json`); the file is gone (P2.2), so `test_the_code_a_page_names_exists[stable/internals/plot-backends.md]` fails until the page is crystallised.
