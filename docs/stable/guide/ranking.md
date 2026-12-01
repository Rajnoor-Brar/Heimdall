---
id: ranking
summary: the Grand Ranking: how statistics.csv becomes each point's loss and rank; costs, gates, the leaderboard, marginals, baseline, the method record, heimdall u-res rank
code: framework/stats/ranking.py, framework/stats/metrics.py, framework/stats/means.py, framework/runner/rankcmd.py, framework/presets/default.toml
---

# Ranking the points

The **Grand Ranking** orders a set's points from its `statistics.csv` ([plots-statistics](plots-statistics.md)), from the rows alone, so a point's number is the same whatever else is in the pool. The engine is `stats/ranking.py` (`ranking.rank`); the settings are `[ranking]` ([keys](../../reference/settings/plot.md)); `heimdall utils explain ranking` lists them with the metrics and the means.

A point's number is its **loss**, lower is better. A metric's contribution on a page is its **cost**. Metrics fall into **categories** ([the metrics](plots-statistics.md#metrics)).

```toml
[ranking]
metrics = { chi2_sigma = 2, log_yield_ratio = 1, tilt = 1 }   # those scored, with weights (default: the preset's eleven, weight 1)
weights = { "d01-*" = 2 }                                     # page weights by object glob
by      = ["pdf", "tune"]                                     # the marginals' quantities (default: every varied one)
baseline = { pdf = "NNPDF23lo" }                              # every loss is also shown against this point
gates   = true                                                # opt-in vetoes
```

A set's `ranking = { … }` lays over it for the set's pages, and a figure's `weight` weighs its page. Names are checked when the file is read. A Run's plot document keeps the `[ranking]` it was written with (`heimdall plot <AER> --with <A>/<E> --keep style` takes the config's).

## The loss

1. **A metric's cost.** With `cost = "thresholds"` (the default), its value is oriented, q (lower is better: the value; higher: its negative; Target One: \|log₁₀ m\|; Target Zero: \|m\|), and hinged on its thresholds: z = 0 within `good`, 1 at `bad`, linear between and beyond. It is then compressed, c = log₂(1 + z): 0 and 1 stay at good and bad, and a cost of 2 is three times bad's excess, not twice, so one wild metric cannot own a loss. An infinitely good value costs 0. `yield_sign`'s thresholds are (0, 1): every page with a non-positive yield costs alike. A `[ranking].thresholds` pair is `[good, bad]` in its metric's polarity's order (good below bad, but above it for Higher the Better; a log-scale metric's above 0), and a reversed pair is refused when the file is read, naming the swap.
2. **A category's cost** is the weighted RMS of its metrics' costs; **a page's loss** the RMS over the categories with a cost, so four metrics of one category weigh as one.
3. **A point's loss** is the `over_pages` mean (RMS by default) of its page losses, a page weighted by its figure's `weight`, else the first `[ranking].weights` glob matching its object, else 1.

A missing metric is skipped; a point with no scored page has no loss and ranks after those that have, before the vetoed. A page's reference curve is not scored; when some pages are against data and others against a curve, only the data pages count. A merged curve scores as any curve: a mean can beat every member.

The opt-in costs, `cost = "median" | "mad" | "minmax" | "surprisal"`, use the curves on the page, so adding a curve moves everyone, and are neither hinged nor compressed; `surprisal` needs a null (`chi2_ndf`, `chi2_sigma`, …). `weights_by = "critic"` refuses fewer than 15 curves. `aggregate = "fisher" | "topsis" | "promethee"` combine otherwise, the last two pool-dependent. `dominated = true` marks a point another beats on every category.

**Metric values.** Beside its loss, each point carries the median over its pages of each metric scored or shown: the values explain the loss and are not in it.

## Gates and the order

The integrity metrics are scored like any other, so a broken curve costs as much as it is broken. **Gates** are opt-in: with `gates = true` (every gate metric: `peak_bin_ratio`, `yield_sign`) or a list, a page fails when a gate metric is at its gate or past it, or infinite (NaN never fails); with `veto_loss`, when its page loss is above it. A point with a failed page is **vetoed**, and ranks after every point that passes, fewer failed pages first, then the smaller loss; it has no rank number, and its reason names the gate, the page count and the largest value. A gate compares the value, never its orientation. A table without the column a gate needs says "not evaluated" in the record, never an error.

Points are ordered by loss, then name. Losses equal to three significant figures share a rank (1, 2, 2, 4).

The **leaderboard** is flat, one order over every page cell, when every cell is measured on the same objects against the same reference (by its `reference` label); otherwise each cell is ranked apart under its band. Either way the record says why.

## Marginals

A table per varied quantity (`[ranking].by`, else every one), a row per value: what one value of a quantity does. A value's **stratum** (a **peer group**) is the points equal to it on every other varied quantity. Each point's ℓ = ln(0.01 + loss) is taken against its stratum's mean, and the value's **matched effect** E is the trimmed mean of those over its strata. Matching removes a stratum's difficulty, including the imbalance gates make.

Vetoed points are out of every marginal, and so are **broken** points: under the thresholds cost, a point whose integrity cost (over its pages) is above 1, its bad threshold's, gates on or off (`ranking.is_broken`). The leaderboard still ranks it; in the marginals its noise would hide real effects. A vetoed point is counted as vetoed, never as broken.

| Column | Holds |
|---|---|
| × vs peers ↓ | e^E, with its standard error over its peer groups |
| × vs best value ↓ | a paired trimmed ratio against the best value, over the groups both hold; "best" on the best row; `same as best (within 2 SE)` |
| typical loss ↓0 | e^M, the trimmed mean level over its points |
| peer groups, set aside each end, vetoed, broken, groups with no peer | its counts: a vetoed or broken point is out of every number, and counted |

The trim is `trim` (α = 0.2): ⌊α n⌋ off each end, at least one of three or more values, and nothing below `trim_min` values (5), when the record says `not trimmed: <n> peer groups, fewer than trim_min = 5`. `trim_min = 0` trims from three; α = 0 trims nothing.

A headline above each table reads `<quantity>: <best>, ×<ratio> against <next>, <n> peer groups`, the indistinguishable values after, and `; <n> broken point(s) left out (integrity past bad)` when some were. A quantity with no matched stratum is ordered by typical loss and says it `cannot be separated from` the quantities that go with it. Under each marginal, its **key metrics**: a row a value, a column a metric of "Metric values", a cell the median over the value's points of each point's value, a plain level, not matched.

Marginals and the baseline need the sweep's values, so a curve merged from several points enters neither.

## Baseline and head to head

**Baseline:** `[ranking].baseline` (`{ quantity = "tag" }` or a point's name) shows each point against the point equal to it on every other quantity: Δloss and Δloss per object, negative better. A point with no partner is listed with the reason.

**Head to head,** only for the pages `[ranking].head_to_head` names (`"<cell>/<object>"` or `"all"`), or `--head-to-head PAGE|all` on `rank`, `plot` and `report`: each pair of a page's curves, the row's loss less the column's. No wins are counted.

## The method record

`rank` returns, with the numbers, a record of every choice it applied, stage by stage: gates, metrics, cost, category, page loss, pages, order, marginals, opt-in. Each choice has its value, its source (`default`, `registry`, `[ranking]`, `set <name>`, `figure`, `--<flag>`, `table`) and a note; a choice that computes something has its formula, as LaTeX and as plain text. A flag over a key (`--by`, `--baseline`, `--trim`, `--head-to-head`, `--detail`) is the source `--<flag>`, and a flag given to `plot` is kept in the sidecar. The Pages stage lists only the weights other than 1, then "every other page" with its count; a figure's weight is the source `figure`, and says so when a glob also matched. The Marginals stage says how vetoed and broken points are treated (`Vetoed points: out`, `Broken points: out`, or `none counted` under another cost), and each quantity's peer groups with their counts.

The record is shown under every table of the summary and the report as "Made by", in full at the summary's front and the report's "How the numbers are made", under each of `rank`'s tables as "made by:", and as `method` in `rank --json` and `statistics.json`. Presenters render it and state no rule of their own. A test fails if a `[ranking]` key, a set's `ranking`, a figure's weight or a flag of `rank` moves a number while the record does not change.

## `heimdall u-res rank`

```bash
heimdall u-res rank Demo/jets/01_pdf --by pdf --baseline pdf=NNPDF23lo   # the leaderboard, marginals and baseline; nothing drawn
heimdall u-res rank Demo/jets                                            # a row a Run, with its serial
```

`--sets NAMES`, `--by QUANTITIES`, `--baseline q=value` (or a point's name), `--trim ALPHA`, `--head-to-head PAGE|all`, `--detail` (each point's metric values, and each marginal's key metrics), `--method` (each table's whole record, and no table), `--json`. It ranks with the `[ranking]` the table's sidecar carries, the flags over it. For `<A>/<E>` the row of a Run is its points' loss over the pages every Run of the errand has; `<A>/<E>/across` reads the errand's own folder. A table of another format is refused: `heimdall u-res stats <AER> --restat` measures it again.

The terminal shortens some words to fit 80 columns (`worst page`, `± SE`, `× vs best`); on a terminal that is not UTF-8, every sign has an ASCII form, never an error. `--json` writes every number that is not finite as null, a vetoed or lossless point's `rank` too (the terminal prints "–"), and says `loss` and `best_loss` in a Run's row.

**Old names.** `[score]`, `score`, `explain score` and an old metric id are what any name a table does not know is: an unknown table, key or metric, refused wherever it is written, in an errand file, a snapshot, a plot document or a report recipe.
