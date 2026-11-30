# P7c · the tuning landscape, F1

From [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md), picked by the developer's Q18 (2026-11-30); written 2026-11-30 against `909c126`. Shared rules: [mpl_common.md](../mpl_common.md). New look keys go into `framework/plot/style/base.toml`, what-is-drawn keys into `framework/schema/run.toml`, each with its explain page and a line in `tests/runner/test_style_read.py`.

### P7c.1 The landscape's numbers (M)
- **Acceptance:**
  - `stats/landscape.py`: for each pair of the set's quantities, each point's ranking loss (the Grand Ranking's, `stats/ranking.py`), profiled over the other quantities: a pair of values takes the lowest loss among the points that share it (assumption 2); with only two quantities, the losses as they are.
  - Its output is arrays (x, y, loss, the point's name), the best point, the top `best_n` points, and both marginals (`Result.marginals`).
- **Check:** `PYT tests/runner/test_landscape.py -k numbers`
- **Files:** `framework/stats/landscape.py`, `tests/runner/test_landscape.py`
- **Seam:** a fixture ranking of 3 quantities → the profiled arrays
- **Blocked by:** round 26
- **Log:**

### P7c.2 The landscape drawn (M)
- **Acceptance:**
  - `framework/plot/figures/landscape.py`, loaded as `bars.py` is: `tricontourf` on a Delaunay `Triangulation` of the points that ran, the points as dots, the best starred, the top `best_n` ringed, each marginal as a side curve (`make_axes_locatable`).
  - Fewer than 3 points, or points on one line: a scatter coloured by loss, and the page says why.
  - A log axis where the quantity's values span more than a factor 100 and are positive.
- **Check:** `PYT tests/runner/test_landscape.py -k drawn`
- **Files:** `framework/plot/figures/landscape.py`
- **Seam:** the figure's artists on a fixture
- **Blocked by:** P7c.1
- **Log:**

### P7c.3 In the stats stage (S)
- **Acceptance:**
  - `[stats] landscape = true`: `write_set` draws a set's landscapes into `stats/<set>/landscape/<q1>-<q2>.<fmt>`; `--no-stat-bars` and `[stats] bars = false` switch them off too (round 22's `bars_wanted`).
  - The summary's html links them; `stamp_of` takes the flag.
  - Sets of one quantity draw none.
- **Check:** `PYT tests/runner/test_statstable.py -k landscape`
- **Files:** `framework/runner/statstable.py`, `run.toml`, the summary's html
- **Seam:** a fixture set's stats folder
- **Blocked by:** P7c.2
- **Log:**
