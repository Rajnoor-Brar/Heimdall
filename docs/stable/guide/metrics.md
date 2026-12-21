---
id: metrics
summary: the metrics a stat set's rows hold: their categories and polarities, those scored by default, opting in, thresholds, edges
code: framework/stats/metrics.py, framework/stats/metrics_shape.py, framework/schemas/presets/default.toml
---

# Metrics

Each row of a stat set's `statistics.csv` ([plots-statistics](plots-statistics.md)) holds a number for each metric `[stats].metrics` names; `[ranking].metrics` names those its loss scores ([ranking](ranking.md)).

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

- **Scored by default,** the default preset's `[ranking] metrics`: `chi2_sigma`, `poisson_dev`, `log_yield_ratio`, `log_dev_shrunk`, `log_dev_l4`, `tilt`, `pull_autocorr`, `peak_pull2`, `log_ratio_roughness`, and the two integrity metrics, `peak_bin_ratio` (a bin far beyond its reference) and `yield_sign` (a yield of zero or less on a cross-section observable). `n_eff` is computed and shown, never scored. `chi2_ndf` is a column, not a default.
- **Opt in,** with `[stats].metrics` to compute and `[ranking].metrics` to score: the rest of the registry. A pooled metric (`consensus_dev`, `band_depth`) depends on the set's other points, and its note says so.
- **Thresholds,** `good` and `bad`, are each metric's, set from draws of a true curve as noisy as its reference; each says why. `[ranking].thresholds` lays over them.
- **Edges:** `peak_bin_ratio` is NaN when no compared bin has a yield; `yield_sign` is NaN on a normalised observable, where a yield's sign means nothing.
