---
id: live-landscape
summary: the tuning landscape, retired into the duet view (round 44): its pair grid, sides and csv as they were, and where each went
affects: plots-statistics, plots-summary, ranking
issue: none
---

# The tuning landscape (live)

## Now holds

- **Retired** (round 44 P5.2, V30): the duet view draws each pair ([views](views.md)). `stats/landscape.py` and `plot/figures/landscape.py` are gone, and the stage removes a set's old `statistics/<set>/landscape/`, said. `[stats] landscape` turns `duet` on or off (no longer with the bar graphs), and `[stats] landscape_map`, else `stats/style.toml`'s `[landscape] map`, is the duet family's loss map; the stage says so once when a key is set. The summary's web page's Landscapes section shows the duets' images, `views/duet/<x>-<y>.png`. What follows is the landscape as it was.

- **The numbers** (round 34 P7c.1, F1): `stats/landscape.landscapes(ranked, values, numbers, best_n)` gives a `Landscape` for each pair of the quantities the ranked points vary, in the order they are met.
  - Each pair of values takes the lowest loss among the points that share it, profiled over the other quantities. With two quantities, each point keeps its own loss.
  - Beside the lowest, each pair holds the mean loss of its points (arithmetic) and the highest, and how many points it has.
  - Each quantity has a side profile: each of its values' best, mean and worst loss over the ranked points with that value.
  - Every loss in a landscape is a ranked point's (a rank and a finite loss); the vetoed are drawn apart and never counted.
  - A landscape holds every ranked point at its place (`ran`), the vetoed apart, the best (rank 1), the top `best_n` by rank, the quantities profiled over, and the ranking's Marginals of both quantities.
  - Its axes are the values' numbers, from the run's `plot.toml` (`statstable.quantity_numbers`). Where a value is not a number, every value sits at its place, 0, 1, …. An axis is logarithmic when its numbers are above 0 and span more than a factor 100.
  - Nothing is measured again: these are the ranking's losses.
  - A set varying one quantity has no landscape.
  - Round 42's `profiles` and `duets` analyses ([stats-analyses](stats-analyses.md)) write the same kind of numbers as tables, their means weighted by the points' priors; the landscape still computes its own (arithmetic, V507).
- **The page** (P7c.2): `framework/plot/figures/landscape.py`, loaded by its path as `bars.py` is; it draws. Its csv is `stats.landscape.write_csv`, written with the set's numbers (round 42 P3.4).
  - The pairs' losses are filled by `tricontourf` on a Delaunay triangulation, made in log10 on a log axis. The scale is `[stats] landscape_map` ([colour maps](colormaps.md); default `viridis`, low loss dark, since 2026-12-03: was `viridis_r`, low loss bright), and logarithmic when the losses span more than a factor 100.
  - The points that ran are dots and the vetoed are crosses. The best is starred, and the rest of the top `best_n` are ringed.
  - Above the map, x's side profile; at its right, y's: best (solid, filled dots), mean (dashed, diamonds) and worst (dotted, triangles). Each is a line with one marker, at its lowest loss (the developer's word, 2026-12-02).
  - In the corner between them, the colour scale across the top and the legend under it: the map's marks, then the three curves.
  - The title names the pair. On a profiled page it says what the page is profiled over.
  - Where a quantity's values are words, each pair of values is a square coloured by its loss, each word in a slot of its own, and its side curves are points with no line between words, the lowest marked larger: filling would invent a continuum between them.
  - With fewer than three pairs, or pairs on one line, the page is a scatter coloured by loss.
  - In both cases, the title says why.
- **The csv** (P7c.4): beside each page, `<x>-<y>.csv` holds three matrices side by side: the pairs' best, mean and worst loss.
  - One top row of x's values (each block's own), one left column of y's values, both in the order they sit on their axes.
  - Each block's first header cell says how its numbers are made (the first also names the axes, "y \ x"). A column between blocks is empty below its header.
  - A pair no ranked point has is empty. Numbers have 10 significant digits.
- **In the stats stage** (P7c.3): `[stats] landscape = true` (the default) draws a set's landscapes into `statistics/<set>/landscape/<x>-<y>.<fmt>`, in the plot's formats (png, pdf, svg), each with its csv.
  - `[stats] bars = false` and `--no-stat-bars` turn them off too (`statstable.landscape_wanted`).
  - The summary's web page shows them in a Landscapes section, after Pages, each image linked to its file. The PDF leaves them out (`document.Images`, `only = "html"`).
  - The set's stamp says whether they were drawn, so every set is measured again once after this change. `landscape.py` is in the stamp's code.

## Decisions

- **V504** Round 34's choices: the axes' numbers are the values' from the run's `plot.toml`; the map takes the ranked points, the vetoed drawn apart; a log axis is triangulated in log10; the scale is `viridis_r`; words are squares in slots of their own; the summary's images are web-only (`document.Images`, `only = "html"`); `write_set` draws no landscape unless asked, and the stamp always says whether it did.
- **V506** The side profiles are the ranked points' own (P7c.4, 2026-12-02, the developer's word on mean and worst). Until then the best curve was the Marginals' untrimmed `best`, which counts vetoed points, so it could fall below every cell of the map.
- **V507** The mean is arithmetic, over the ranked points (the developer's choice). Gave up: the geometric mean; counting vetoed points.

## Stable pages need

- `plots-statistics`: `statistics/<set>/landscape/`, its csv, and `[stats] landscape`.
- `plots-summary`: the Landscapes section, on the web page alone.
- `ranking`: the landscape as a view of the losses, profiled, beside the Marginals.
