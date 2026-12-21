---
id: example-rank
summary: which point fits the data best: what is measured, the leaderboard and its record, weighting observables, marginals and a baseline, a report to hand round
code: framework/stats/ranking.py, framework/utilities/rank/rank.py, framework/reports/report.py
---

# Which value fits best

The [sweep](sweep.md) drew four pT0Ref values against ZEUS data. This page turns those pages into a verdict: a loss for each point, a leaderboard, and a report. Every command here was run on that sweep.

**On this page:** [What is measured](#what-is-measured) · [The leaderboard](#the-leaderboard) · [Telling it what matters](#telling-it-what-matters) · [Looking closer](#looking-closer) · [A report](#a-report) · [Reading the numbers honestly](#reading-the-numbers-honestly)

## What is measured

A run that draws pages against data also measures them (the `stats` stage): for each point and each observable, a row of **metrics** in `statistics/numbers/` (χ²-like compatibility, normalisation, bin-by-bin shape, trend, local defects, integrity). Nothing to configure for this: the preset `heimdall:default` chooses the metrics, and a data map gives them something to compare with.

```bash
heimdall u-res stats Demo/mpi/01_pt0          # measure again, without drawing pages (kept if nothing changed; --restat forces)
```

Which metrics exist, their categories and thresholds: [metrics](../guide/metrics.md). What is measured, when, and where it is kept: [plots-statistics](../guide/plots-statistics.md).

## The leaderboard

```bash
heimdall u-res rank Demo/mpi/01_pt0
```

```
Leaderboard:
    point                              loss ↓0   worst page  its loss ↓0  Statistical compatibility ↓0  Normalisation ↓0 …
1.  $p_{T0}^{\mathrm{ref}}$ = 2.2 GeV     2.57  d01-x01-y01         3.11                          4.23               1.8
2.  $p_{T0}^{\mathrm{ref}}$ = 2.5 GeV     2.59  d01-x01-y01         3.29                          4.56              1.48
3.  $p_{T0}^{\mathrm{ref}}$ = 1.9 GeV     2.99  d01-x01-y01         3.32                          5.01              1.51
4.  $p_{T0}^{\mathrm{ref}}$ = 2.8 GeV      3.3  d01-x01-y01         3.42                          5.83              2.38
  made by: Gates: off (default). …
```

Lower is better. Each `made by:` line says how the number was made: the cost of a metric, the mean over categories, then over pages, the weights, the order, ties. `--method` prints that record alone; the same record closes the summary and the report.

In short: each metric's value becomes a **cost** against two fixed thresholds (0 at good, 1 at bad, growing slowly past bad); a category's cost is the rms of its metrics'; a page's loss the rms of its categories'; a point's loss the rms of its pages'. The thresholds are the metric's own, so a point's loss does not depend on which other points are in the pool. The whole chain: [ranking](../guide/ranking.md).

## Telling it what matters

In the errand file:

```toml
[ranking]
metrics  = { chi2_sigma = 2, log_yield_ratio = 1, tilt = 1 }   # score only these, with these weights
weights  = { "d01-*" = 2 }                                     # an observable's weight, by glob on its name
baseline = { pt0ref = "pt22" }                                 # every loss also shown against this point
gates    = true                                                # a broken page vetoes its point
```

An existing Run keeps the `[ranking]` it was written with; take the file's with `heimdall plot Demo/mpi/01_pt0 --with Demo/mpi --keep style`, then measure again. For one look only, the command line overrides: `--by`, `--baseline`, `--trim`. Every `[ranking]` key: [plot settings](../../reference/settings/plot.md#ranking).

## Looking closer

```bash
heimdall u-res rank Demo/mpi/01_pt0 --by-value             # each value's best points: the answer per quantity
heimdall u-res rank Demo/mpi/01_pt0 --baseline pt0ref=pt22 # every loss against that point
heimdall u-res rank Demo/mpi/01_pt0 --by-observable d01-x01-y01   # one observable's leaderboard
heimdall u-res rank Demo/mpi/01_pt0 --detail               # each point's metric values beside its loss
heimdall u-res rank Demo/mpi/01_pt0 --json                 # the same numbers for a script
```

With two or more varied quantities (the sweep's `pt0_isr` configuration), the **marginals** say how much each value of one quantity helps, over every value of the others; `--within isr=as120` ranks only the points with that value. Every flag: [rank](../guide/rank.md).

To browse instead: `statistics/summary.html` (sortable tables, the method record) and `statistics/explorer.html` (filter and sort every number).

## A report

```bash
heimdall u-res report Demo/mpi/01_pt0 --plan    # its sections: results, pages, tools, the method record
heimdall u-res report Demo/mpi/01_pt0           # an A4 PDF and a web page in reports/Demo/mpi/01_pt0/
```

A report of several Runs, or of your own sections, starts from a recipe: `heimdall u-res report --init Demo/mpi/01_pt0` writes one listing every set and page, to cut down. More: [reports](../guide/reports.md).

## Reading the numbers honestly

- **Statistics first.** At a few thousand events a point, the losses above differ by less than their noise. Compare two seeds of one point ([scale](scale.md)) before trusting a gap.
- **A loss is not a χ² probability.** It is a weighted mean of costs on fixed thresholds, chosen to rank, not to test. A p-value combination exists (`aggregate = "cct"` or `"tippett"`, [ranking](../guide/ranking.md)).
- **The worst page names where a point is weakest.** Look at that page before believing the order.
- **Gates are off by default:** a broken curve costs through its integrity metrics. Turn them on once you know what a broken curve looks like in your study.
