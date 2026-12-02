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
- **Log:** 2026-12-02: `test_landscape.py -k numbers` passes: three quantities make three pairs, each pair profiled over the third (its lowest loss, c = x everywhere); two quantities keep each point's own; one makes none; b's factor 1000 a log axis; words at their places.

### P7c.2 The landscape drawn (M)
- **Acceptance:**
  - `framework/plot/figures/landscape.py`, loaded as `bars.py` is: `tricontourf` on a Delaunay `Triangulation` of the points that ran, the points as dots, the best starred, the top `best_n` ringed, each marginal as a side curve (`make_axes_locatable`).
  - Fewer than 3 points, or points on one line: a scatter coloured by loss, and the page says why.
  - A log axis where the quantity's values span more than a factor 100 and are positive.
- **Check:** `PYT tests/runner/test_landscape.py -k drawn`
- **Files:** `framework/plot/figures/landscape.py`
- **Seam:** the figure's artists on a fixture
- **Blocked by:** P7c.1
- **Log:** 2026-12-02: `-k drawn` passes (a TriContourSet, b's axis log, the best's star and the top's rings at their points, four axes, the profile said; one line and two pairs a scatter that says why; words as squares). Drawn and seen: α_s × pT0 over a tune and α_s × tune; the ticks at the joints and the words' fill fixed (notes).

### P7c.3 In the stats stage (S)
- **Acceptance:**
  - `[stats] landscape = true`: `write_set` draws a set's landscapes into `stats/<set>/landscape/<q1>-<q2>.<fmt>`; `--no-stat-bars` and `[stats] bars = false` switch them off too (round 22's `bars_wanted`).
  - The summary's html links them; `stamp_of` takes the flag.
  - Sets of one quantity draw none.
- **Check:** `PYT tests/runner/test_statstable.py -k landscape`
- **Files:** `framework/runner/statstable.py`, `run.toml`, the summary's html
- **Seam:** a fixture set's stats folder
- **Blocked by:** P7c.2
- **Log:** 2026-12-02: `test_statstable.py -k landscape` passes: landscape/a-b.png written and on summary.html, none without the switch, the stamp takes the flag, `landscape_wanted` off with the bars.

### P7c.4 Mean and worst beside the best; the matrices in a csv (S, the developer's word, 2026-12-02)
- **Acceptance:** each pair and each value carry their best, mean (arithmetic) and worst loss over the ranked points; the side curves draw all three; the colour scale and the legend stand in the corner between the side curves; `<x>-<y>.csv` beside each page holds the three matrices side by side, one top row of x values, one left column of y values.
- **Check:** `PYT tests/runner/test_landscape.py tests/runner/test_statstable.py`
- **Files:** `framework/stats/landscape.py`, `framework/plot/figures/landscape.py`, `tests/runner/test_landscape.py`, `tests/runner/test_statstable.py`, `docs/live/landscape.md`
- **Seam:** the fixture's ranking (three quantities) and its drawn page and csv
- **Log:** 2026-12-02: the four new checks failed on the old code (no mean or worst, the legend above the side curve, no csv); after, the two files pass, 45 tests. Drawn and seen on the fixture: the numeric pair and a word pair; each side curve was given its own marker after the word pair showed three identical dots.
