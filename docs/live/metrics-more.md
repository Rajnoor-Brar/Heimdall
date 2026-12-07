---
id: live-metrics-more
summary: round 50's opt-in metrics (w1_shift, runs_z, bump_z, band_depth, pooled) and aggregates (cct, tippett over metrics with a null)
affects: ranking
issue: none
code: framework/stats/metrics.py, framework/stats/metrics_shape.py, framework/runner/measure.py
---

# More metrics and aggregates (live)

## Now holds

- **Four opt-in metrics** (round 50 P4.1–P4.2, R42 § Phase 7, A13), in `stats/metrics_shape.py`, registered in `metrics.REGISTRY`. None is in the default preset, so no set's numbers move; a set names one in `[stats] metrics` (and `[ranking] metrics` to score it). `heimdall utils explain ranking.<id>` gives each one's thresholds, their why and what it is blind to.

  | Id | Category | Polarity | Good, bad | Measures |
  |---|---|---|---|---|
  | `w1_shift` | similarity | lower | 0.002, 0.02 | Wasserstein-1 between the normalised shapes over the axis's span: a copy moved by d reads d / span |
  | `runs_z` | defects | target zero | 2.5, 5 | Wald–Wolfowitz runs of the residuals' signs as z: negative, stretches on one side; NaN when every sign is one |
  | `bump_z` | defects | lower, no floor | 4, 10 | the largest excess over any run of bins, a Poisson tail Šidák-corrected for the N(N+1)/2 runs, as z (within ±37.5) |
  | `band_depth` | quality | higher | 0.3, 0.1 | modified band depth among the set's points on the observable: about ½ central, 2/n outside the rest |

- **Their thresholds come by V254's method**: 10⁴ draws of the test spectrum's true curve as noisy as its reference (40 bins, a falling exponential, Poisson at 100 counts a unit), seed 20261208; `band_depth`'s from 2000 pools of 20 such curves. Each entry's `why` holds the numbers.
- **`bump_z` counts a normalisation** (a curve high overall is one long bump) and is blind to a dip; `runs_z` is blind to a curve wholly on one side, which `log_yield_ratio` sees.
- **`band_depth` is pooled** (`pool=True`, as `consensus_dev`): `stats.table.set_rows` gives it the set's points on the observable; no Run table holds it (`run_table.intrinsic`). Its value moves when a point is added. A set of fewer than 3 points leaves it empty and says so: `stats: <set>: band_depth rank(s) a point among the set's others, which needs 3 points; it has 1: left empty` (`measure.pooled_short`).

## Stable pages need

- `ranking`: the four metrics in its catalogue, `band_depth` among the pooled ones.
