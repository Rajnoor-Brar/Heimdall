# Phase 1 · Target Zero and the floor

Verified when: `REGISTRY["pull_autocorr"].excess(-0.9) == excess(0.9)`, the code holds one orientation, and every header and key shows the five names.

### Step 1.1 · `zero`, `floor`, one orientation (S)
- **Acceptance:**
  - R1 and R2 hold. `pull_autocorr` is `polarity="zero"`, thresholds unchanged (0.35, 0.8); its `note` gains "negative: pulls that alternate sign bin to bin". `chi2_sigma` has `floor=None` and scores as before.
  - `bars._distance` goes through `Metric.oriented` (R5), and `bars._ranking` words a `zero` metric's order "closest to 0 first".
  - The registry test: every polarity is one of the five; every `lower` metric with `floor == 0.0` is ≥ 0 on every fixture curve of `test_stats_metrics.py`; `chi2_sigma.floor is None`; `pull_autocorr.polarity == "zero"`. The log confirms, by reading `ranking.py`'s gate check, that a gate compares the value and not its orientation.
- **Files:** `framework/stats/metrics.py` (`:84-87`, `Metric` `:115`, `oriented` `:146`, `_edge` `:155`, `pull_autocorr` `:662`, `chi2_sigma` `:616`); `framework/plot/figures/bars.py` (`_distance` `:323`, `_ranking` `:386-387`); `tests/runner/test_stats_registry.py`, `tests/runner/test_stats_metrics.py`.
- **Test seam:** `metrics.REGISTRY` directly, and `bars._distance` on a Target Zero value.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stats_registry.py tests/runner/test_stats_metrics.py tests/runner/test_stats_ranking.py`
- **Blocked by:** 0.1.

### Step 1.2 · The names and glyphs from the metric (S)
- **Acceptance:**
  - `GLYPH`, `ASCII` and `PHRASE` are gone; `grep -rn "GLYPH\|PHRASE\|metrics.ASCII" framework/` finds only R3's functions. Their readers move: `bars.py` (`LEGEND` `:520`, `LOWER` `:521`, `_glyph` `:525`, `:651`, `MARGINAL_HEADERS` `:727`), `stats/table.py:104` (the sidecar's `phrase`), `runner/house.py:210`, `runner/rankcmd.py:122-126, 232`.
  - A header shows ↓0 or ↓ by floor; the reading key (`LEGEND`) lists all six forms with their names; the record's polarity Choice (`ranking.py:561`) reads `<name>, <scale> scale` and gives the floor where one applies.
  - `docs/live/grand-ranking-choices.md` gains: Target Zero and `pull_autocorr`; the floor; that an older Run with a negative `pull_autocorr` ranks lower when re-ranked.
- **Files:** as above; `docs/live/grand-ranking-choices.md`; `tests/runner/test_rank_cli.py`, `test_summary_layout.py`, `test_report.py`, `test_stats_ranking.py`.
- **Test seam:** `rankcmd.lines_of` for the terminal headers (UTF-8 and ASCII), `bars.summary_model` for the summary's headers and legend. Name each golden string that changes in the log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_rank_cli.py tests/runner/test_summary_layout.py tests/runner/test_report.py tests/runner/test_stats_ranking.py tests/runner/test_house.py tests/runner/test_docs.py`
- **Blocked by:** 1.1.

## Log
- **1.1 done.** `POLARITIES` gains `zero`; `oriented` is `|T(m)|` for it, and `_edge` takes a `zero` metric's thresholds as given (R1). `Metric.floor = 0.0` by default, `chi2_sigma` has `floor=None`, and `_check_floors` at import refuses a polarity outside `POLARITIES` or a floor other than 0 on a non-lower metric (R2). `pull_autocorr` is `zero`, thresholds (0.35, 0.8), its note naming a negative value. `bars._distance` is `Metric.oriented` for every scored polarity (R5): ranks unchanged for `lower` and `one`; `n_eff` (higher, log) now sorts by −log10 instead of −value, the same order. `bars._ranking` says "closest to 0 first" for `zero`. `GLYPH`/`ASCII`/`PHRASE` gained a `zero` entry so 1.1 stands alone; 1.2 deletes them. Gates, read in `ranking._gates` (`:627-633`), compare the value itself (`name ≥ level`), never its orientation. New `test_stats_registry.py::test_target_zero_and_the_floor`; on the old code it fails at `autocorr.polarity == "zero"`. Check: `test_stats_registry.py test_stats_metrics.py test_stats_ranking.py test_summary_layout.py`, 297 passed.
