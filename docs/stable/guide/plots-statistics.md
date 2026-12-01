---
id: plots-statistics
summary: the numbers behind each page: when a set is measured, [stats], statistics.csv's columns and sidecar, the metrics, the bar graphs
code: framework/stats/, framework/runner/statstable.py, framework/presets/default.toml, framework/plot/figures/bars.py, framework/plot/engine/stats.py
---

# Statistics of the pages

Every page's curves get numbers, computed on the page (after voiding, alignment and normalisation, over the x span auto-range and gutters give), so the drawing agrees with them. The engine writes the bins it measured, in each curve's `stats.json`; `framework/stats/` computes every metric from them ([engine](../internals/engine.md)). They go in `results/…/statistics/<set>/statistics.csv`, a row per page and curve. How the rows become each point's loss and rank: [ranking](ranking.md); the document that shows them: [plots-summary](plots-summary.md).

## When a set is measured

- **The stats stage.** A run measures after its plot stage, unless its `stages` (`[errand] stages`, or `--stages`) leave `stats` out. `heimdall plot` draws only; `heimdall plot <AER> --stages plot,stats` draws and measures.
- **Alone:** `heimdall u-res stats <A>/<E>/<R>` measures without drawing, in a fraction of the time. Measuring reads the pages with the engine, as drawing does, so the numbers are those of the pages drawn.
- **Kept when unchanged.** After a set is measured, `statistics/<set>/inputs.sha256` is written last: the stamp of what its numbers were made from, the sha256 of each page's `stats.json`, the errand's `[stats]` and `[ranking]` and the set's own `ranking`, the bar graphs' formats, and the statistics code. At the next drawing, a set whose stamp is unchanged, `statistics.csv` there, is left as it is, byte for byte, and one line says `stats: <set>: unchanged since <time>: kept`. A title, a colour or any style alone changes no stamp; numbers that changed always do. `--restat` measures every set whatever its stamp; it is refused when the job's stages have no `stats`.
- **Nothing to measure:** a config read with `presets = false` and no `[stats]` of its own draws its pages, says `stats: nothing measured: presets = false and no [stats]`, and leaves any `statistics/` there as it was.
- **Read, not measured:** `heimdall u-res rank <A>/<E>/<R>` ranks a table already measured: [ranking](ranking.md#heimdall-u-res-rank).

## `[stats]`

`[stats]` measures otherwise than pages draw; what it leaves unset is the pages' own. [Its keys](../../reference/settings/plot.md). Its defaults come from Heimdall's default preset, `heimdall:default` ([errand-file](errand-file.md#presets)), which owns the default metrics.

```toml
[stats]
sets      = ["totality"]
objects   = ["d01-*", "d02-*"]
normalise = "area"                                     # compare shapes, whatever the pages draw
reference = { generator = "py8", pdf = "NNPDF23lo" }   # against this curve ("data": the default; "curves": each page's first)
metrics   = ["chi2_sigma", "log_yield_ratio", "tilt", "chi2_ndf"]   # the columns computed
centres   = "mid"                                      # or "barycentre", for tilt and roughness
summary   = { density = "compact" }                    # the summary's look
```

## The table

`statistics.csv` has these columns first, in this order; each metric `[stats].metrics` names that is not among them follows, a column each. A bin-less page has them empty.

| Column | Holds |
|---|---|
| `page`, `cell`, `object`, `curve`, `point` | which page, the curve's label, its point; `run` after `point` when Runs are together |
| `reference`, `is_reference` | what it is compared with: the data, else the page's first curve |
| `bins`, `area`, `area_err` | its finite bins in the range; Σ y·Δx and its error |
| `ref_area`, `cmp_area` | on the reference's bins the curve covers (the *compared bins*): each one's area there |
| `abs_area`, `yield_weighted_abs_dev` | Σ \|y − y_ref\|·Δx, and over `ref_area`: shape and normalisation both count |
| `yield_ratio`, `mean_bin_ratio`, `mean_abs_ratio_dev` | `cmp_area` / `ref_area`; the ratio pad's mean height; its mean distance from one |
| `chi2`, `ndf`, `chi2_ndf` | Σ (y − y_ref)² / (σ² + σ_ref²) over bins with an error, their number, the ratio |

**The sidecar.** `statistics.json` beside it holds `format = 3`, the columns, and for each metric column its category, polarity and its words, scale, thresholds, whether it is scored by default, shown or a gate, its note and why its thresholds are what they are; then the `[ranking]` the table was ranked with and where each key came from, the page weights, the sweep's `values` (`{point: {quantity: tag}}`), `merged` for a merged curve, and the method record ([ranking](ranking.md#the-method-record)). A sidecar of format 2 reads as format 3, under today's ids, and is never rewritten; a csv with no sidecar is format 1 and reads as before.

`legend.metric = "chi2_ndf"` puts one after each legend entry. A [`metric` figure](plots-figures.md) draws one as a page per object.

## Metrics

`heimdall utils explain ranking` lists them by category; `heimdall utils explain ranking.<name>` shows one in full: its polarity, thresholds and why, and what it needs. A metric answers one **category**: compatibility, normalisation, accuracy (shape bin by bin), similarity (shape as distributions), trend, defects, integrity, and quality (the curve alone, with no reference). The log ratio is floored at 1 % of the reference, so a hole costs a finite amount and an exact curve nothing.

Its **polarity** says which way is better, a glyph in every header (ASCII on a terminal that is not UTF-8):

| Glyph | ASCII | Words |
|---|---|---|
| ↓0 | `[v0]` | Lower the Better, floor 0 |
| ↓ | `[v]` | Lower the Better, no floor (a z, as `chi2_sigma`) |
| ↑ | `[^]` | Higher the Better |
| →1 | `[=1]` | Target One, scored on \|log₁₀ m\| |
| →0 | `[=0]` | Target Zero, scored on \|m\| (`pull_autocorr`) |
| ○ | `[o]` | Descriptor: shown, never scored |

- **Scored by default,** the default preset's `[ranking] metrics`: `chi2_sigma`, `poisson_dev`, `log_yield_ratio`, `log_dev_shrunk`, `log_dev_l4`, `tilt`, `pull_autocorr`, `peak_pull2`, `log_ratio_roughness`, and the two integrity metrics, `peak_bin_ratio` (a bin far beyond its reference) and `yield_sign` (a yield of zero or less on a cross-section page). `n_eff` is computed and shown, never scored. `chi2_ndf` is a column, not a default.
- **Opt in,** with `[stats].metrics` to compute and `[ranking].metrics` to score: the rest of the registry. Some need a null distribution or the page's other curves (their note says).
- **Thresholds,** `good` and `bad`, are each metric's, set from draws of a true curve as noisy as its reference; each says why. `[ranking].thresholds` lays over them.
- **Edges:** `peak_bin_ratio` is NaN when no compared bin has a yield; `yield_sign` is NaN on a normalised page, where a yield's sign means nothing.

## Bar graphs

`statistics/<set>/bars/<cell>/<object>.<fmt>`: A4 portrait, a panel for each metric `[ranking].metrics` scores that the rows have a number for, grouped by category, a bar a curve. A bar 20 times the others' median or more is cut at the panel's end, its value written beside it. Colours above and below the base: blue and orange as drawn; violet and golden yellow when cut; pink and red when absurd (a million times the median, or infinite).

**Without them.** `[stats] bars = false`, or `--no-stat-bars` on `plot`, `stats` and `report` for that job whatever the key, draws no `bars/`: the measuring still writes `statistics.csv`, `statistics.json` and the summary (its ranking tables' bars are TeX), and declared `metric` figures. Its lines say `bar graphs off`, and `--plan` says why. The flag is not a ranking setting: it is in no method record. A set's stamp holds whether bars were drawn, so a set measured without them is measured again once they are on.
