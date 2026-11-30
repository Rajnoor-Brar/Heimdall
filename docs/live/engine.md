---
id: live-engine
summary: the numpy engine: a page's numbers (curves as drawn, ranges, legend place, ratios, statistics) as Paint computes them, for any backend
affects: paint, plot-backends
issue: none
---

# The engine (live)

## Now holds

- **`framework/plot/engine/`**, imported as `plot.engine`, computes what Paint computed for a page, in Paint's order: load → void → align → normalise → envelope → x range and gutter → the statistics' span → explicit x ends → logit x → y range → explicit y ends → logit y → legend → statistics → ratio.
- **`page.numbers(page, reader)`** takes a page (its `document`, the curves and data by YODA file and path, and its `style`) and gives a frozen `PageNumbers`: the curves, data and bands as drawn, `x`, `y`, `span`, `largest`, `voided`, `data_bins`, `data_x`, `x_tool`, `y_tool`, `legend`, `ratios`, `statistics`, `warnings` (Paint's words, returned, never printed) and `method`, each choice by name.
- **Its files:** `to_ranges_json()` and `to_stats_json()` write Paint's `ranges.json` and `stats.json` field for field, at Paint's digits (`%.10g`; the measured bins `%.17g`). A number that is not finite is `null` in both: Paint printed `-nan` in `ranges.json`, which is not JSON. `to_ratio()` is `--dump-ratio`.
- **Loading** (`load.series`) gives what App_yd2rt and Paint gave: an Estimate1D's value (NaN as 0) and the mean of its total error's sizes; a Histo1D's sum of weights and √sumW2, not divided by width; a Scatter2D's points, `err` the mean of the low and high y errors (Q20), both kept in `err_lo` and `err_hi`. A `Reader` reads each file once, keyed by path and modification time.
- **A heat map** (`heat.py`): its object's edges read from YODA (a Histo2D or an Estimate2D); explicit ends that leave no range, or miss the object, are refused in Paint's words (`heatmapRefusal`), x first; each axis shows its ends widened to the whole bins holding them, within the object (`PageNumbers.x`, `.y`), which mpl draws. Its `ranges.json` is still `{"heatmap": true}`. A metric page (`/statistic/…`) is read from its YODA like any page.
- **mpl is the default backend** (`[plot] backend`, round 23 P2.6). Only `"root"` (Paint) has the points' YODAs merged into a ROOT file and the reference data converted (App_yd2rt): a drawing without it merges and converts nothing, and its page documents carry no `file` (the ROOT names' `object` stays, which the statistics' table reads for a curve's point). Old `.root` files are left where they are.
- **The legend:** `auto` is Paint's place; `best` is left to matplotlib and said `"best"`; a named place gives `""`.
- **Arithmetic as Paint's:** sums run in bin order in Python floats, and `cmath` gives C's `log10`, `pow` and `sqrt` (±inf, NaN where Python raises), so the answers equal Paint's.
- **Imports:** the standard library, numpy, yoda (in the loader), `runner.errors` and `runner.hepfiles`; never matplotlib or ROOT (`test_imports`).
- **A page as held names its inputs by YODA** (`Page.document`): each curve's `yoda` file and `path`, its `raw` (the `/RAW` twin's YODA path), each band member's and the data's `yoda` and `path`, beside the ROOT names Paint reads (`file`, `object`; Paint's raw name as `root_raw`, written to Paint's TOML as `raw` by `for_root`). The engine reads the YODA names only.
- **The plot stage computes every page's numbers** (`plot._computed`, in-process, one `Reader` a drawing): `Page.computed` holds them, `Page.ranges` is their `to_ranges()`, and `<page>.toml.ranges.json` and `.stats.json` beside each document are the engine's (written again after Paint, which writes its own `stats.json` as it draws). Paint only draws (no `--ranges`, `--ranges-only`); a drawing without `root` runs no Paint. A page the engine refuses is said failed (by Paint, when Paint draws) and drawn by no backend; legend.metric's numbers come from the engine's `stats.json`.
- **The stats stage measures with the engine** (`measure._measure` calls `plot._computed`): its pages' `stats.json` are the engine's, and Paint is not run (nor needed) to measure. A page the engine refuses "could not be read". `framework/plot/engine/*.py` is in the statistics' code hash (`statstable.CODE_FILES`), so every set is measured once more after this change, as expected.
- **mpl draws the engine's numbers** (`mpl/backend._page`): the curves, data and bands as the engine made them (voided, aligned, normalised, enveloped; `_Points` reads a series as a scatter, its errors below and above as loaded, a band curve's envelope), the axes' ranges and ROOT's choice (`_limits`), the ratio pad's window (`ratio.window`, Paint's `ratioRange`: each curve's weighted ratio inside x), and `auto`'s legend place. `best` is matplotlib's `loc="best"` (Q7). `mpl/transforms.py` is gone.
- **Checked against** `tests/golden/paint/`: Paint's frozen answers for 88 pages (`tests/runner/test_engine_*.py`).

## Decisions

- **V470** The engine ports Paint, numbers and all; a number that changes is a later choice, never a porting slip (design 16). Its sums stay sequential, so its answers equal Paint's rather than fall within a tolerance.
- **V471** A non-finite number in the engine's `ranges.json` is `null`, where Paint printed `-nan`, which no JSON reader takes.
- **V473** mpl is the default backend, and nothing is converted to ROOT unless Paint draws (design 16 Q3). Paint stays a backend until round 24.
- **V472** mpl's ratio window is Paint's: each curve's ratio over the reference on the reference's bins (weighted), not the reference over itself, nor only bins whose edges match. The old rule could stop the window short of a curve and cut it off.

## Stable pages need

- `paint`: the engine computes what Paint did. `plot-backends`: mpl reads the engine from round 23 P2. `plot-backends` still names `framework/plot/mpl/transforms.py` in its `code:` and its text (the transforms, Paint's `ranges.json`); the file is gone (P2.2), so `test_the_code_a_page_names_exists[stable/internals/plot-backends.md]` fails until the page is crystallised.
