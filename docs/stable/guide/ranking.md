---
id: ranking
summary: the Grand Ranking: how a stat set's statistics.csv becomes each point's loss and rank: the chain, weights, coverage, gates, strata, marginals, baseline, the method record
code: framework/stats/ranking.py, framework/stats/chain.py, framework/stats/settings.py, framework/stats/aggregate.py, framework/stats/order.py, framework/stats/method.py, framework/stats/means.py, framework/stats/metrics.py, framework/stats/analyses/marginals.py, framework/utilities/rank/rank.py, framework/schemas/presets/default.toml
---

# Ranking the points

The **Grand Ranking** orders a stat set's points from its `statistics.csv`, a row a point and observable ([plots-statistics](plots-statistics.md)), from the rows alone, so a point's number is the same whatever else is in the pool (but under the pool-dependent options below). The engine is `stats/ranking.py` (`ranking.rank`), the chain `stats/chain.py`; the settings are `[ranking]` ([keys](../../reference/settings/plot.md)); [rank](rank.md) ranks a measured table at the terminal; `heimdall utils explain ranking` lists them with the metrics and the means.

**On this page:** [The loss](#the-loss) · [Gates and the order](#gates-and-the-order) · [Marginals](#marginals) · [Baseline and head to head](#baseline-and-head-to-head) · [The method record](#the-method-record)

A point's number is its **loss**, lower is better. A metric's contribution on an observable is its **cost**. Metrics fall into **categories** ([metrics](metrics.md)).

```toml
[ranking]
metrics = { chi2_sigma = 2, log_yield_ratio = 1, tilt = 1 }   # those scored, with weights (default: the preset's eleven, weight 1)
weights = { "d01-*" = 2 }                                     # observable weights by glob
by      = ["pdf", "tune"]                                     # the marginals' quantities (default: every varied one)
baseline = { pdf = "NNPDF23lo" }                              # every loss is also shown against this point
gates   = true                                                # opt-in vetoes
```

A stat set's `ranking = { … }` lays over it for that set. Names are checked when the file is read; an old name (`over_pages`, a weight keyed by a plot set's page) is refused, naming its new one. A Run's plot document keeps the `[ranking]` it was written with (`heimdall plot <AER> --with <A>/<E> --keep style` takes the config's).

## The loss

1. **A metric's cost.** With `cost = "thresholds"` (the default), its value is oriented, q (lower is better: the value; higher: its negative; Target One: \|log₁₀ m\|; Target Zero: \|m\|), and hinged on its thresholds: z = 0 within `good`, 1 at `bad`, linear between and beyond. It is then compressed, c = log₂(1 + z): 0 and 1 stay at good and bad, and a cost of 2 is three times bad's excess, not twice, so one wild metric cannot own a loss. An infinitely good value costs 0. `yield_sign`'s thresholds are (0, 1): every observable with a non-positive yield costs alike. A `[ranking].thresholds` pair is `[good, bad]` in its metric's polarity's order (good below bad, but above it for Higher the Better; a log-scale metric's above 0), and a reversed pair is refused when the file is read, naming the swap.
2. **The chain.** A set's rows go `cost → over_metrics → over_categories → over_objects`: a category's cost is the `over_metrics` mean of its metrics' costs, an observable's loss the `over_categories` mean over the categories with a cost (so four metrics of one category weigh as one), a point's loss the `over_objects` mean of its observables' losses. Each is a mean of `heimdall utils explain ranking`'s registry, `rms` by default.
3. **The weights** are manual times automatic: a metric's (`[ranking] metrics`; times CRITIC's with `weights_by = "critic"`), a category's (`category_weights`), an observable's (the set's `objects` and `groups`, a group's weight split over its members present; else the first `[ranking].weights` glob matching its short name, its path or its name; else 1; divided by its summed Spearman |ρ| with the others with `objects_by = "decorrelated"`). A point's prior (`priors`, a product over its values' tags) and its peer group's (`stratum_weights = "points"`) weigh points only where points are averaged, the marginals and the analyses' means, never a point's own loss. `debias = true` shows each metric's value less its null (χ²/ndf 1, a pull 0) beside it in "Metric values", never in a cost.

**Coverage.** With a set's `coverage = "any"`, a point missing an observable is ranked over those it has; its `n of N` is in `rank --json` (`pages`, `of_pages`), the record's Order names it short of observables, and the leaderboard's `observables` column, shown only then, marks it.

A missing metric is skipped; a point with no scored observable has no loss and ranks after those that have, before the vetoed. When some observables are against data and others against a point, only those against data count.

The opt-in costs, `cost = "median" | "mad" | "minmax" | "surprisal"`, use the set's other points on the observable, so adding a point moves everyone, and are neither hinged nor compressed; `surprisal` needs a null (`chi2_ndf`, `chi2_sigma`, …). `weights_by = "critic"` refuses fewer than 15 points.

`aggregate` combines otherwise: `fisher`; `topsis` and `promethee`, pool-dependent; `cct`, the Cauchy combination of every observable's p-values, valid under any correlation; `tippett`, the least p, Šidák-corrected for their number, so one bad observable alone flags its point.

`cct` and `tippett` need every scored metric to have a null (`chi2_ndf`, `chi2_sigma`, `tail_excess_sigma`), and a set naming another is refused. `dominated = true` marks a point not in the `pareto` analysis' first front.

**Metric values.** Beside its loss, each point carries the median over its observables of each metric scored or shown (the `values` analysis): the values explain the loss and are not in it.

## Gates and the order

The integrity metrics are scored like any other, so a broken curve costs as much as it is broken. **Gates** are opt-in: with `gates = true` (every gate metric: `peak_bin_ratio`, `yield_sign`) or a list, an observable fails when a gate metric is at its gate or past it, or infinite (NaN never fails); with `veto_loss`, when its loss is above it.

A point with a failed observable is **vetoed**, and ranks after every point that passes, fewer failed observables first, then the smaller loss; it has no rank number, and its reason names the gate, the count and the largest value. A gate compares the value, never its orientation. A table without the column a gate needs says "not evaluated" in the record, never an error.

Points are ordered by loss, then name; the `leaderboard` and `ranks` views draw the order. Losses equal to three significant figures share a rank (1, 2, 2, 4).

The **leaderboard** is flat, one order over every point, unless the set ranks `within` quantities: then each row's `stratum` is its point's tags of them (`generator=py8`), each stratum is ranked apart, a leaderboard each under its band, and two are never merged. The record's Order says `boards: one` or `a stratum each`, naming them.

## Marginals

A table per varied quantity (`[ranking].by`, else every one), a row per value: what one value of a quantity does. A value's **stratum** (a **peer group**) is the points equal to it on every other varied quantity. Each point's ℓ = ln(0.01 + loss) is taken against its stratum's mean, and the value's **matched effect** E is the trimmed mean of those over its strata. Matching removes a stratum's difficulty, including the imbalance gates make.

Vetoed points are out of every marginal, and so are **broken** points: under the thresholds cost, a point whose integrity cost (over its observables) is above 1, its bad threshold's, gates on or off (`marginals.is_broken`). The leaderboard still ranks it; in the marginals its noise would hide real effects. A vetoed point is counted as vetoed, never as broken.

| Column | Holds |
|---|---|
| × vs peers ↓ | e^E, with its standard error over its peer groups |
| × vs best value ↓ | a paired trimmed ratio against the best value, over the groups both hold; "best" on the best row; `same as best (within 2 SE)` |
| typical loss ↓0 | e^M, the trimmed mean level over its points |
| peer groups, set aside each end, vetoed, broken, groups with no peer | its counts: a vetoed or broken point is out of every number, and counted |

The trim is `trim` (α = 0.2): ⌊α n⌋ off each end, at least one of three or more values, and nothing below `trim_min` values (5), when the record says `not trimmed: <n> peer groups, fewer than trim_min = 5`. `trim_min = 0` trims from three; α = 0 trims nothing.

A headline above each table reads `<quantity>: <best>, ×<ratio> against <next>, <n> peer groups`, the indistinguishable values after, and `; <n> broken point(s) left out (integrity past bad)` when some were. A quantity with no matched stratum is ordered by typical loss and says it `cannot be separated from` the quantities that go with it. Under each marginal, its **key metrics**: a row a value, a column a metric of "Metric values", a cell the median over the value's points of each point's value, a plain level, not matched.

Marginals and the baseline need the sweep's values, so a curve merged from several points enters neither. The `marginals`, `profile` and `duet` views draw these losses, a quantity's values and each pair's, profiled over the others ([plots-statistics](plots-statistics.md#views)).

## Baseline and head to head

**Baseline:** `[ranking].baseline` (`{ quantity = "tag" }` or a point's name) shows each point against the point equal to it on every other quantity, in its stratum: Δloss and Δloss per observable, negative better. A point with no partner is listed with the reason.

**Head to head,** only for the observables `[ranking].head_to_head` names (an observable, `"<stratum>/<object>"` with the object's short name, `"/<object>"` in a set with no `within`, or `"all"`), or `--head-to-head PAGE|all` on `rank`, `plot`, `stats` and `report`: each pair of its points, the row's loss less the column's, and each metric's cost. No wins are counted.

## The method record

`rank` returns, with the numbers, a record of every choice it applied, stage by stage: gates, metrics, then each chain step (its mean and source, its weights other than 1), order, marginals, opt-in, analyses. Each choice has its value, its source (`default`, `registry`, `[ranking]`, `set <name>`, `figure`, `--<flag>`, `table`) and a note; a choice that computes something has its formula, as LaTeX and as plain text.

A flag over a key (`--by`, `--baseline`, `--trim`, `--head-to-head`, `--detail`) is the source `--<flag>`, and a flag given to `plot` is kept in the sidecar. The observables' step lists only the weights other than 1, then the rest with their count; a set's own weight says so when a glob also matched.

The Marginals stage says how vetoed and broken points are treated (`Vetoed points: out`, `Broken points: out`, or `none counted` under another cost), and each quantity's peer groups with their counts.

The record is shown under every table of the summary and the report as "Made by", in full at the summary's front and the report's "How the numbers are made", under each of `rank`'s tables as "made by:", and as `method` in `rank --json` and `statistics.json`. Presenters render it and state no rule of their own. A test fails if a `[ranking]` key, a set's key, its `ranking` or a flag of `rank` moves a number while the record (or `set.json`) does not change.
