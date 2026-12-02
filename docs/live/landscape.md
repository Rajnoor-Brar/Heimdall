---
id: live-landscape
summary: the tuning landscape, a page for each pair of a set's varied quantities: their losses filled, the best starred, each quantity's best loss beside
affects: plots-statistics, plots-summary, ranking
issue: none
---

# The tuning landscape (live)

## Now holds

- **The numbers** (round 34 P7c.1, F1): `stats/landscape.landscapes(ranked, values, numbers, best_n)` gives a `Landscape` for each pair of the quantities the ranked points vary, in the order they are met.
  - Each pair of values takes the lowest loss among the points that share it, profiled over the other quantities. With two quantities, each point keeps its own loss.
  - A landscape holds every ranked point at its place (`ran`), the vetoed apart, the best (rank 1), the top `best_n` by rank, the quantities profiled over, and the ranking's Marginals of both quantities.
  - Its axes are the values' numbers, from the run's `plot.toml` (`statstable.quantity_numbers`). Where a value is not a number, every value sits at its place, 0, 1, …. An axis is logarithmic when its numbers are above 0 and span more than a factor 100.
  - Nothing is measured again: these are the ranking's losses.
  - A set varying one quantity has no landscape.
- **The page** (P7c.2): `framework/plot/figures/landscape.py`, loaded by its path as `bars.py` is.
  - The pairs' losses are filled by `tricontourf` on a Delaunay triangulation, made in log10 on a log axis. The scale is `viridis_r`, low loss bright, and logarithmic when the losses span more than a factor 100.
  - The points that ran are dots and the vetoed are crosses. The best is starred, and the rest of the top `best_n` are ringed.
  - Above and at the right, each quantity's best loss at each value: the Marginals' untrimmed `best`. Then a colour bar.
  - The title names the pair. On a profiled page it says what the page is profiled over.
  - Where a quantity's values are words, each pair of values is a square coloured by its loss, each word in a slot of its own, and its marginal has no line between words: filling would invent a continuum between them.
  - With fewer than three pairs, or pairs on one line, the page is a scatter coloured by loss.
  - In both cases, the title says why.
- **In the stats stage** (P7c.3): `[stats] landscape = true` (the default) draws a set's landscapes into `statistics/<set>/landscape/<x>-<y>.<fmt>`, in the plot's formats (png, pdf, svg).
  - `[stats] bars = false` and `--no-stat-bars` turn them off too (`statstable.landscape_wanted`).
  - The summary's web page shows them in a Landscapes section, after Pages, each image linked to its file. The PDF leaves them out (`document.Images`, `only = "html"`).
  - The set's stamp says whether they were drawn, so every set is measured again once after this change. `landscape.py` is in the stamp's code.

## Stable pages need

- `plots-statistics`: `statistics/<set>/landscape/` and `[stats] landscape`.
- `plots-summary`: the Landscapes section, on the web page alone.
- `ranking`: the landscape as a view of the losses, profiled, beside the Marginals.
