---
id: live-stats-analyses
summary: a ranked stat set's analyses as a registry, each a pure function of the ranked set to its tables; the duet matrix's axis split
affects: plots-statistics, plots-summary, ranking, errand-file
issue: none
code: framework/stats/analyses/__init__.py, framework/stats/analyses/duets.py, framework/stats/analyses/profiles.py, framework/stats/analyses/slices.py, framework/stats/analyses/categories.py, framework/stats/analyses/robustness.py, framework/stats/analyses/pareto.py, framework/stats/analyses/ensemble.py, framework/runner/measure.py, framework/stats/analyses/sensitivity.py, framework/stats/analyses/correlations.py, framework/stats/analyses/rankstats.py, framework/runner/statstable.py
---

# A stat set's analyses (live)

## Now holds

- **The registry** (`stats/analyses/__init__.py`, P5.1, V552): an analysis is an id, its needs (`values`: the points' values known; `baseline`; `observables_named`: `[ranking] head_to_head`; `two_varied`) and a function of the ranked set (`Inputs`: its rows, ranking, values, `best_n`) to its tables. Every one whose needs are met is computed; a set's `analyses = [...]` narrows them, each name checked. `--plan` says a line a set, and the record's Analyses stage names each computed with its tables and what it chose (its `choices`, e.g. robustness' B and seed), and each left out with why.
- **The writer** (`analyses.write`): `statistics/<set>/<id>.csv`, or `<id>/<name>.csv` for a table of its own; a float at 10 digits, an absent value empty; an analysis not computed, or a table with no row, leaves no file. `best_by_value.csv` and `observables/<o>.csv` are byte for byte the writers' before them.
- **The tables:**

  | id | holds |
  |---|---|
  | `leaderboard` | each point's rank, cell, loss, worst observable, gate, `observables` n of `of` N, `dominated` (with `[ranking] dominated`: not in `pareto`'s front 1) |
  | `values` | each point's median over its observables of every metric the rows carry; `<m> debiased` beside it with `debias = true` |
  | `observables` | point × observable loss; `observables/<o>.csv` each observable's leaderboard |
  | `marginals` | each quantity's values: matched effect, its error, level, best; the rank spread of the value's points (`rank_median`, `rank_16`, `rank_84`, `rank_best`, `rank_worst`; V8) |
  | `best_by_value` | each value's best points |
  | `categories` | each point's cost per category and its share of the squared loss |
  | `profiles/<q>` | each value of q: best, mean and worst over its points, of the loss, each category and each metric (a metric's best by its polarity; a descriptor's none); `log_mean` for the loss and a cost |
  | `duets/<q>-<r>` | each stratum q = a, r = b: mean, `log_mean`, best, worst loss; each axis's sections. `.matrix`: a row a panel and cell, `panel_row`, `panel_column` and the panel's tiers as columns |
  | `slices/<o>` | each (quantity, value): its points' mean loss, metric values and costs on o; `slices/worst` the leader's 10 worst observables |
  | `sensitivity` | each varied quantity's and pair's share of the scored points' ln-loss variance, ℓ = ln(δ + L): `term`, `kind` (main, interaction, residual), `df`, `ss`, `share` of Σ(ℓ − ℓ̄)², `method`, `empty_strata` (a pair's strata with no point), `points`. On a full grid (every combination, each as often) by matched effects; else type-II ANOVA on statsmodels' dummy-coded design, each term's sum of squares by nested least squares (`anova_lm(typ=2)`'s on a full-rank design; its Wald sums exceed the total where an empty stratum makes the design rank-deficient: pdf 4.05 of it on the copy's antikt set) and its `df` the rank it adds, what the points can estimate (11 of pdf × jet_dr's nominal 25 on the copy); its main effects alone where the points leave the interactions no residual, and none where not even those ("not estimable" in the record). `sensitivity/observables`: the same per observable, of its loss |
  | `correlations` | Spearman's ρ with its n (pairwise-complete): `metrics` (metric × metric over point and observable), `observables` (observable × observable over the points' losses), `quantities` (a number-valued quantity against each metric's median and the loss; a word-valued one left out and said). `<x>.tree`: each square matrix's average-linkage tree on 1 − |ρ|, its merges (`parent`, `child`, `height`) and its leaves' order. A constant metric has no ρ, said |
  | `robustness` | each point's `rank`, and over B = `[ranking] bootstrap` (200, at least 20) resamples of the observables, drawn with replacement and ranked again by the chain: `rank_median`, `rank_16`, `rank_84`, `p_best` (the share it leads its board in), `resamples` (those that rank it). Seeded by the set's numbers stamp, its first 16 hex digits (I5): the same set, the same bytes. `robustness/chains`: Kendall's τ-b of the recorded order against each other chain's (each of `over_metrics`, `over_categories`, `over_objects` set to `linear`, the arithmetic mean, then `max`; each weighting away from 1 set to 1), its n, and the 3 points that move most |
  | `pareto` | each point's non-dominated front over its categories' costs, a board apart, by repeated non-dominated sorting (q dominates p: no worse on each of p's costs, better on one; a cost q lacks counts as infinite); a point with no category has none. `pareto/groups`: the same over the groups' losses when the set has groups, a group's loss its observables' by `over_objects`, each weighted as ranked |
  | `ensemble` | each point's modified band depth (J = 2) among its board's curves on each observable, from the store's measured bins (a set-level entry's own curve where there is no data): per bin [C(n, 2) − C(a, 2) − C(c, 2)] / C(n, 2), a and c the curves strictly below and above, a bin fewer than 3 curves have left out, averaged over its bins. `depth`: the median over its observables; `flagged`: under the board's 5th percentile of it, at least the least deep (ties alike), named in the record. `ensemble/<o>`: the band, each bin's median and MAD × 1.4826 over the set's curves, with their count |
  | `baseline` | each point against the named baseline |
  | `head_to_head` | the named observables' points pairwise: the loss and each metric's cost, a − b |

  A mean over points (profiles, duets, slices) is weighted by their priors (`[ranking] priors`). `log_mean` is the mean in ℓ = ln(δ + L), as the marginals average, turned back into a loss: one far-off point moves it by its ratio, not its size (on the copy, a duet cell with the worst pdf in it: mean 3.21, `log_mean` 2.13, its best 1.39).
- **The duet matrix** (`duets.split`, V553): a panel per stratum of R, the other varied quantities. One: a row of panels; two: a grid; three or more: every split of R into two axes, each the product of its quantities' values, the one nearest 8–12 panels on both (ties: the more even). No split keeps both at 12 or fewer: the quantity with the fewest values is averaged, until one does, and the duet says so in the record (`{a: 3, b: 4, c: 2, d: 5}` → a × b = 12, c × d = 10).
- **The summary's per-metric detail** (P5.4) shows each point's `values` number, the median over its pages, and says so; it keeps no mean of its own.

## Decisions

- **V552** An analysis is a registry entry, a pure function of the ranked set to its tables; every one whose inputs exist is computed, a set's `analyses` narrows. Gave up: a figure computing its own numbers.
- **V553** The duet matrix's axis split: R's quantities on two axes nearest 8–12 panels each; past 12 on both, the fewest-valued quantity averaged and said. Gave up: a panel axis per quantity.
- **V556** The five analyses R42 gives scipy and statsmodels run on them: the base holds both since round 44 (P1.0), imported inside a function alone (pandas beside statsmodels, as its formulas' frame); the type-II sums are nested least squares on statsmodels' design, not `anova_lm`'s. A pair with empty strata keeps ANOVA's estimate over the strata it has, its `empty_strata` counted and its df what its points estimate (the copy: pdf × jet_dr, 14 of 36 strata empty, 0.5 % of the variance on 11 df; "not estimable" would have hidden a number that is small and measured); the points that leave no residual drop the interactions, then the term. Gave up: numpy re-implementations held to the packages by skipped tests (Y1), and "not estimable" for every pair with an empty stratum.

## Stable pages need

- `plots-statistics`: the analyses and their tables, `[stats.sets.<name>] analyses`.
- `plots-summary`: the detail tables' median.
