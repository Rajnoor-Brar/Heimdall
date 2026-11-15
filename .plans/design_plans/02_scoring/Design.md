# 02 · Design spec

## Polarity

**Today** (`stats/metrics.py`): `POLARITIES = ("lower", "higher", "one", "descriptor")` (`:84`), with `GLYPH`, `ASCII` and `PHRASE` beside it (`:85-87`). `Metric.oriented` (`:146-153`) gives T(m) for lower, −T(m) for higher and |log10 m| for one. `_edge` (`:155-157`) orients a threshold the same way.

**Changed:**
- `POLARITIES` gains `"zero"`. `oriented` returns `abs(self._scaled(value))` for it. `_edge` returns the threshold as given for `"zero"`, as it does for `"one"`, since the thresholds are on |value| already.
- `Metric` gains `floor: float | None = 0.0`. It is meaningful for `lower` alone; any other polarity with a non-default floor is refused when the registry is built. `chi2_sigma` sets `floor=None`.
- `GLYPH`, `ASCII` and `PHRASE` become functions of the metric, not of the polarity alone, since `lower` has two forms (↓0 and ↓). A `SHOWN` mapping holds the developer's names: Lower the Better, Higher the Better, Target One, Target Zero, Descriptor.
- Every consumer of `GLYPH[...]` or `PHRASE[...]` moves to the metric's own: `bars.py` (`LOWER` and the headers, `:727`), `rankcmd.py` (`:240`), `report.py`, `typeset.py`, `webpage.py`. The implementer greps for `GLYPH`, `ASCII` and `PHRASE` and changes each site.
- `pull_autocorr`: `polarity="zero"`. Its `note` gains "negative: pulls that alternate sign bin to bin".

**The method record** (`stats/ranking.py`) already names each metric's polarity. It gains the floor where one applies. The record's test (V281: a setting that moves a number must be named in the record) needs no change to its rule, only to its expected text.

**Registry test** (`tests/runner/test_stats_registry.py`):
- every metric's polarity is one of the five;
- for every `lower` metric with `floor=0.0`, its value on each fixture curve of `test_stats_metrics.py` is ≥ 0 (this catches a signed metric that forgot `floor=None`);
- `chi2_sigma.floor is None`; `pull_autocorr.polarity == "zero"`.

## The trim's floor

- `means.trim_count(n, alpha)` (`means.py:210-212`) gains `minimum: int = 0`: it returns 0 when `n < minimum`.
- `trimmed_se(values, alpha, minimum)` passes it through. `Trimmed.g` is 0 in that case, so the record can say why.
- The schema gains `[ranking.trim_min]` in `framework/schema/run.toml` beside `[ranking.trim]`: int, at least 0, default 5, with its note. The reference is regenerated from it.
- `ranking.marginals` reads `trim_min` from the ranking settings and writes the sentence "not trimmed: n peer groups, fewer than trim_min = m" into the marginal's record when `g == 0` because of it.

## The key-metrics table

- A new item of the summary's document, built in `bars.summary_model`, after each marginal: a `Table` with the value's label, then a column per metric in `metric_names` that is default or shown, in the leaderboard's order.
- The data: from the rows already in hand (`statstable.write_set` ranks once and passes the ranking, `statstable.py:103`). Group the rows by point, take each point's median over its pages per metric, then the median over the value's points. No second ranking and no second read.
- Shading: by the metric's cost of that cell value (`Metric.excess`), as V296's "Metric values" does. That code is reused, not copied.
- Renderers: the HTML page (`webpage.py`) and the LaTeX typesetter (`typeset.py`) read items by their fields, so a `Table` item draws in both with no new code. The A4 matplotlib layout (`paper.py`) draws it too while it lives; 05 replaces it.
- `heimdall rank --detail` (`rankcmd.py`) prints it under each marginal with `_grid`.

## What this does not touch

A metric's computed value; `statistics.csv`'s columns; any identity; gates (a gate compares the value, not its orientation; the implementer confirms by reading `gate` in `ranking.py`).
