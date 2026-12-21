---
id: stats-views
summary: every stats view: the question it answers, what it reads and draws, when and where it is drawn
code: framework/schemas/views.toml, framework/stats/views.py, framework/painter/figures/views.py
generated: true
---

# Stats' views

Generated from `framework/schemas/views.toml`; change it there. A stat set's `views = [...]` replaces the defaults (the views on by default), `["+id", "-id"]` edits them, and `"+metric:<metric>:<quantity>"` declares a `metric` view. A default that cannot run is left out with why. Where: S the summary, H the web page alone, R the report, E the explorer, P reachable from plot sets.

| View | Question | Reads | Drawn as | On | Where | A file a | What it shows |
|---|---|---|---|---|---|---|---|
| `leaderboard` | Who is best: each point's loss, as its categories' shares of it | leaderboard, categories | layer: bars | yes | S R E | none | a bar a point, the top 25 and every vetoed, its loss stacked by its categories' shares; best ★, top N ○ |
| `ranks` | How sure is the order: each point's rank over resamples | robustness | layer: intervals | yes | S E | none | each point's median rank over the bootstrap, its 16–84 % interval and P(rank 1), the top 25 |
| `forest` | Each value's matched effect on the loss | marginals | layer: intervals | when named | S R | none | each value's effect against its matched peers ± its standard error, sections by quantity; drawn in marginals |
| `rank_spread` | Where each value's points rank | marginals | layer: intervals | when named | S R | none | each value's points' ranks: median, 16–84 %, best to worst; drawn in marginals |
| `marginals` | What each value does: its effect and where its points rank | marginals | sides: intervals, intervals | yes | S R | none | forest and rank_spread on shared rows |
| `parallel` | Every point across the quantities and its loss | leaderboard, values, marginals | layer: axes | varied >= 3 | S E | none | an axis per varied quantity, then the loss; a line a point coloured by its loss, the best on top; a quantity's values up its axis by their marginal loss, the worst on top as on the loss axis ([parallel] nodes_sorted, loss_inversed); two pages, the lines then the values named ([parallel] split) |
| `duet` | Two quantities together: each stratum's loss | duets | sides: grid, lines, lines | yes | S R E | pair | a pair's heat grid, a cell its stratum's loss ([duet] cell: mean, best or worst), each value's best, mean and worst at the sides; [duet] form = "contour": a pair whose values are one number each drawn at those numbers as a filled contour (levels bands, best_lines at 1.5× and 2× the best), else a grid, said in its subtitle; with three quantities or more varied, overview: every pair's grid small, as a triangle, one colour scale (overview.pdf, the summary's); the overview and duet_matrix stay grids |
| `duet_matrix` | Two quantities in each stratum of the rest | duets | facets: grid | yes | S | pair | a panel per stratum of the other quantities, laid out by duets' split; one colour scale; the web page alone past 12 panels |
| `profile` | One quantity: its values' best, mean and worst loss | profiles | layer: lines | yes | S | quantity | a line each for the best, mean and worst loss of the points with each value |
| `sensitivity` | Which quantity moves the loss, on each observable | sensitivity | sides: grid, bars | yes | S | none | observable × term shares of the ln-loss variance as a grid, the set's shares as bars above; past 40 observables, over pages |
| `strata` | Where it goes wrong: each slice's costs on an observable | slices | layer: grid | yes | S H R P | observable | rows every (quantity, value), columns the metrics by category and the loss, a cell the slice's mean cost, its raw mean printed; the summary holds the 10 observables where the leader is worst, the web page all |
| `correlations` | Which metrics and which observables say the same | correlations | sides: grid, tree | yes | S | matrix | metric × metric and observable × observable Spearman ρ, clustered (average linkage), each with its tree |
| `consensus` | A flagged point's curves against the ensemble | ensemble | layer: steps, steps | flagged | S H P | observable | each observable's flagged curves as ratios to the ensemble median, over the band (median ± MAD); their names below the axes ([consensus] legend_at) |
| `pareto` | Trade-offs: each pair of categories' costs and the fronts | pareto, leaderboard, categories | layer: scatter | categories >= 2 | S | none | a page a pair of categories ([pareto] pairs: the varied ones by their mean shares; "top", the two largest alone), a point per point, its front its marker, the pair's own front joined; with three categories or more, overview: every pair at once as a triangle (overview.pdf, the summary's) |
| `duet_slices` | Two quantities on one observable | duets | facets: grid | yes | H | pair | a pair's duet matrix over one observable's loss, a file for each of the 10 observables where the leader is worst |
| `observable_bars` | Each observable's own best points | observables | layer: bars | yes | H P | observable | an observable's top N points by their loss on it, best first |
| `metric` | One metric over a quantity's values | values | layer: lines | declared | H P | none | declared as views = ["+metric:<metric>:<quantity>"]: a line per stratum of the other quantities |
| `distribution` | Each ranking metric over the set's points | values | facets: steps | yes | H | none | a panel a ranking metric: its points' values binned by the analysis, its good and bad thresholds marked; [distribution] look: mpl, or root (ROOT's histogram, its entries, mean and RMS boxed) |
