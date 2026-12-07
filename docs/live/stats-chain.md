---
id: live-stats-chain
summary: a stat set's ranking as a chain of registry means with their weights; coverage any, within's boards, the record by step
affects: ranking, plots-statistics, plots-summary, errand-file
issue: none
code: framework/stats/chain.py, framework/stats/settings.py, framework/stats/order.py, framework/stats/method.py, framework/stats/ranking.py
---

# The ranking's chain (live)

## Now holds

- **The chain** (`framework/stats/chain.py`, P4.2, V551): a set's rows ranked as `v --cost--> c --over_metrics--> C --over_categories--> L[p,o] --over_objects--> L[p]`, each arrow a mean of `means.REGISTRY` named by its `[ranking]` key (`cost`, `over_metrics`, `over_categories`, `over_objects`; `rms` each by default; `over_pages` is read as `over_objects`, said once). The defaults are the ranking before round 42 to the last bit (`tests/runner/legacy_ranking.py`, frozen at P3's end, held `==` on every loss, category and marginal, until round 50 P4.4 retired it: the chain's own tests hold its numbers): where a step is `rms` with unit weights it keeps that ranking's order of operations.
- **The weights** (A7), manual × automatic: a metric's (`[ranking] metrics`; × CRITIC's with `weights_by = "critic"`), a category's (`category_weights`), an observable's (the set's `objects` and `groups`, a group's weight split among its members present, no over-groups step: A6; else `[ranking] weights` globs, a figure's `weight` first; ÷ its summed Spearman |ρ| with the others with `objects_by = "decorrelated"`). A point's prior (`priors`, a product over its values' tags) and the peer groups' (`stratum_weights = "points"`) weigh points only where points are averaged, the marginals, never a point's own loss. `debias = true` shows each metric's value less its null (χ²/ndf 1, a pull 0) beside it in "Metric values", never in a cost.
- **Coverage `any`** (P4.3, A8): a point missing an observable is ranked over those it has; each point's `n of N` is in `heimdall u-res rank --json` (`pages`, `of_pages`), and a point under N is named in the record's Order ("short of observables") and has the leaderboard's `observables` column, bold (` *` at the terminal); the column is shown only where a point is short.
- **`within`** (P4.3, A9): a set's `within = [quantities]` makes each row's `cell` its point's stratum (`spec.stratum`: `generator=py8`), written so in its statistics.csv; the engine ranks every cell apart, a leaderboard each, and never merges two (the rule that judged two cells alike by their objects' names is gone). The record's Order says `boards: one` or `a stratum each`, naming them.
- **The record by step** (P4.5): each chain step's stage holds its mean and source, then its weights not at 1, then the rest in one line; the bridges used are named where they act (`over_pages read as over_objects`; a `weights` glob keyed by a plot set's page, `<batch>/d01*`, read on the observable as `d01*`), and each is said once by the stage. A stat set key that moves a number moves the record (or its set.json): `test_chain.py`'s `CHANGED`, as `test_stats_ranking.py`'s `EXAMPLES` for `[ranking]`.
- **The ranking's files** (P4.4): `stats/ranking.py` keeps `PointLoss`, `Ranking` and `rank`, and re-exports every name a caller reads as `ranking.<name>`. The rest moved, unchanged but for names now read across files (`said`, `stages`, `pages_stage`, `gated`, `ordered`, `aggregated`, `median`): `stats/settings.py` (`Settings`, `settings_of`, `overlaid`, the keys, the chain's among them); `stats/chain.py` (observations, costs, CRITIC's weights, the chain's steps); `stats/aggregate.py` (the nulls and fisher, topsis, promethee); `stats/order.py` (gates, boards, ties, the short points); domination is `stats/analyses/pareto.py`'s front 1 since round 44 (`pareto.mark`); `stats/method.py` (`Method`, `Choice`, the notes and formulas, the record's stages); `stats/analyses/` (`marginals`, `best_by_value`, `observables`, `baseline`, `head_to_head`).

## Decisions

- **V551** The ranking is a chain of four registry means with their weights (cost, over metrics, over categories, over observables); a group is a split weight, not a step; the defaults are the old ranking to the last bit. Gave up: a vectorised chain (it rounds otherwise) and an over-groups step.

## Stable pages need

- `ranking`: the chain and its keys, the weights (A7), coverage `any` and the `observables` column, `within`'s boards, the record by step, the bridges; its `code:` line names the files the ranking was cut into (P4.4), not `ranking.py` alone.
- `errand-file`: the chain's `[ranking]` keys and `[stats.sets.<name>] within` (generated from the schema).
