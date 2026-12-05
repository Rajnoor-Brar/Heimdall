---
id: live-stats-analyses
summary: a ranked stat set's analyses as a registry, each a pure function of the ranked set to its tables; the duet matrix's axis split
affects: plots-statistics, plots-summary, ranking, errand-file
issue: none
code: framework/stats/analyses/__init__.py, framework/stats/analyses/duets.py, framework/stats/analyses/profiles.py, framework/stats/analyses/slices.py, framework/stats/analyses/categories.py, framework/runner/statstable.py
---

# A stat set's analyses (live)

## Now holds

- **The registry** (`stats/analyses/__init__.py`, P5.1, V552): an analysis is an id, its needs (`values`: the points' values known; `baseline`; `observables_named`: `[ranking] head_to_head`; `two_varied`) and a function of the ranked set (`Inputs`: its rows, ranking, values, `best_n`) to its tables. Every one whose needs are met is computed; a set's `analyses = [...]` narrows them, each name checked. `--plan` says a line a set, and the record's Analyses stage names each computed with its tables and each left out with why.
- **The writer** (`analyses.write`): `statistics/<set>/<id>.csv`, or `<id>/<name>.csv` for a table of its own; a float at 10 digits, an absent value empty; an analysis not computed, or a table with no row, leaves no file. `best_by_value.csv` and `observables/<o>.csv` are byte for byte the writers' before them.
- **The tables:**

  | id | holds |
  |---|---|
  | `leaderboard` | each point's rank, cell, loss, worst observable, gate, `observables` n of `of` N, `dominated` |
  | `values` | each point's median over its observables of every metric the rows carry; `<m> debiased` beside it with `debias = true` |
  | `observables` | point × observable loss; `observables/<o>.csv` each observable's leaderboard |
  | `marginals` | each quantity's values: matched effect, its error, level, best; the rank spread of the value's points (`rank_median`, `rank_16`, `rank_84`, `rank_best`, `rank_worst`; V8) |
  | `best_by_value` | each value's best points |
  | `categories` | each point's cost per category and its share of the squared loss |
  | `profiles/<q>` | each value of q: best, mean and worst over its points, of the loss, each category and each metric (a metric's best by its polarity; a descriptor's none); `log_mean` for the loss and a cost |
  | `duets/<q>-<r>` | each stratum q = a, r = b: mean, `log_mean`, best, worst loss; each axis's sections. `.matrix`: a row a panel and cell, `panel_row`, `panel_column` and the panel's tiers as columns |
  | `slices/<o>` | each (quantity, value): its points' mean loss, metric values and costs on o; `slices/worst` the leader's 10 worst observables |
  | `baseline` | each point against the named baseline |
  | `head_to_head` | the named observables' points pairwise: the loss and each metric's cost, a − b |

  A mean over points (profiles, duets, slices) is weighted by their priors (`[ranking] priors`). `log_mean` is the mean in ℓ = ln(δ + L), as the marginals average, turned back into a loss: one far-off point moves it by its ratio, not its size (on the copy, a duet cell with the worst pdf in it: mean 3.21, `log_mean` 2.13, its best 1.39).
- **The duet matrix** (`duets.split`, V553): a panel per stratum of R, the other varied quantities. One: a row of panels; two: a grid; three or more: every split of R into two axes, each the product of its quantities' values, the one nearest 8–12 panels on both (ties: the more even). No split keeps both at 12 or fewer: the quantity with the fewest values is averaged, until one does, and the duet says so in the record (`{a: 3, b: 4, c: 2, d: 5}` → a × b = 12, c × d = 10).
- **The summary's per-metric detail** (P5.4) shows each point's `values` number, the median over its pages, and says so; it keeps no mean of its own.

## Decisions

- **V552** An analysis is a registry entry, a pure function of the ranked set to its tables; every one whose inputs exist is computed, a set's `analyses` narrows. Gave up: a figure computing its own numbers.
- **V553** The duet matrix's axis split: R's quantities on two axes nearest 8–12 panels each; past 12 on both, the fewest-valued quantity averaged and said. Gave up: a panel axis per quantity.

## Stable pages need

- `plots-statistics`: the analyses and their tables, `[stats.sets.<name>] analyses`.
- `plots-summary`: the detail tables' median.
