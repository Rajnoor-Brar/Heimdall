# P4 · New metrics and aggregates

Design: [R42](../../design_plans/20_stats/R42_stats.md) § Phase 7 (A13). Live doc: `docs/live/metrics.md` (read at pickup; the registry's live page, or the generated metrics reference).

Each is opt-in: a registry entry in `framework/stats/metrics.py` with category, polarity, thresholds and their why. The thresholds come by V254's method (draws of a true curve as noisy as its reference). Each has a note on what it is blind to and a test on a built spectrum. Nothing in a default set changes, so no set's numbers move.

`chebyshev` is not added (gate 3).

## Steps

**P4.1 `w1_shift`, `runs_z`, `bump_z`** (M).

| Id | Category | Measures | Verified when |
|---|---|---|---|
| `w1_shift` | similarity | Wasserstein-1 between the normalised shapes, over the window's width: a horizontal shift | a copy shifted by d gives d over the width, to 1e-9 |
| `runs_z` | defects | Wald–Wolfowitz runs of the residual signs, as z | alternating residuals at its bound; random signs within good on 10⁴ draws |
| `bump_z` | defects | the largest excess over any run of bins, Poisson-tailed, with the trials factor | one planted bump past bad, the rest within good |

- Thresholds: each one's good and bad from 10⁴ draws of a true curve (V254), the draw's seed fixed, the numbers and their seed in the entry's why.
- Acceptance: the three spectrum tests; each is listed by `heimdall u-res metrics` (or its help page) with its blind spot.
- Check: `python -m pytest -q tests/runner/test_stats_metrics.py tests/runner/test_rankstats.py`.
- Files: `framework/stats/metrics.py` (or `framework/stats/metrics_shape.py` if a new file reads better beside 755 lines: the implementer's choice, said), `tests/runner/test_stats_metrics.py`.
- Blocked by: P0.

**P4.2 `band_depth`, a pooled metric** (S).
- Modified band depth of a point's curve among the set's points, on S-8's pooled path (as the other pooled metrics in `metrics.py`).
- Polarity: higher is better (deeper is more central); the leaderboard reads it as a loss by its polarity.
- Acceptance: a planted outlier among 20 points is lowest; a set of one point refuses it, saying why.
- Check: `python -m pytest -q tests/runner/test_stats_metrics.py tests/runner/test_run_table.py`.
- Files: `framework/stats/metrics.py`, `framework/stats/run_table.py` (only if pooled metrics are listed there), tests.
- Blocked by: P4.1.

**P4.3 `cct` and `tippett` aggregates; `_gammaincc` → scipy** (S).
- `aggregate = "cct"` (Cauchy combination, safe under correlation) and `"tippett"` (the smallest p, Šidák-corrected) beside `fisher` in `stats/aggregate.py:aggregated` (`:72`).
- Only over metrics with a null (`null_p`, `:56`). A chain naming one over metrics without a null is refused at plan time, naming which metrics have one.
- `_gammaincc` (`:20`) becomes `scipy.special.gammaincc` (scipy is in the stack; round 44's Postponed). Surprisal's tests hold to 1e-12.
- Acceptance: on a built cube, the order each must give (a correlated pair does not double its weight under `cct`; one bad page alone flags under `tippett`); a refused chain names the null metrics; surprisal equal to 1e-12.
- Check: `python -m pytest -q tests/runner/test_chain.py tests/runner/test_chain_scopes.py tests/runner/test_stats_ranking.py tests/runner/test_ranking_settings.py`.
- Files: `framework/stats/aggregate.py`, `framework/stats/method.py` (its record's lines), `framework/schema/run.toml` (`[ranking.aggregate]`'s choices) + generated, tests.
- Blocked by: P0.

**P4.4 `legacy_ranking` goes** (XS).
- `tests/runner/legacy_ranking.py` kept `ranking.rank` for S-10's equality test until phase 6. It goes, with the test that reads it (`tests/runner/test_chain.py`), whose equality is now held by the chain's own tests.
- `stats/ranking.py`: what nothing else imports goes too (grep at pickup); the stable `guide/ranking.md`'s mention is filed, never edited (I-from round 42).
- Check: `python -m pytest -q tests/runner/test_chain.py tests/runner/test_imports.py`; `ruff check framework tests`.
- Blocked by: P4.3.

**P4.5 Live doc** (XS). The metrics' and aggregates' live doc or the regenerated reference. **V594:** `cct` and `tippett` aggregate only over metrics with a null, refused otherwise; `band_depth` is pooled, its value depending on the set.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P4.2, P4.4.
