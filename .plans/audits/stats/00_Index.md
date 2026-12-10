# Audit · statistics, coupled to plot sets (2026-12-03)

Stage 1 ([work](../../../docs/rules/work.md) § Auditing). Read from the code at `0dedc4a`: `framework/runner/measure.py`, `statstable.py`, `plot.py:55-80`, `framework/plot/engine/page.py:360-450`, `engine/stats.py`, `engine/ranges.py`, `framework/stats/` (all of it: `table.py`, `bins.py`, `metrics.py`, `means.py`, `merge.py`, `ranking.py`, `landscape.py`, `presets.py`), `framework/presets/default.toml`, the docs `plots-statistics`, `ranking`, `plots-sets`, `plot-stage`, `decisions-statistics`, `live/landscape`, `live/stats-speed`, and the research note `.plans/Stat_metrics.md` (`.plans/Stat_vis.md` is empty: nothing to read). No code changed, nothing run.

## How it works today, in one paragraph

The stats stage (`measure._measure`) builds the **plot's own page documents** again, with `[stats]`'s few page keys laid over `[plot]`'s (`measure.py:125-158`), for the plot sets it measures (`[stats].sets`, else `[plot].draw`). The engine reads each page exactly as for drawing (`page.py`), and on the page's x span compares each curve with the page's reference (the data, else its first curve), writing the compared bins. `stats/table.py` turns a page into rows (one a curve) and computes the registry's metrics; rows are grouped by **(set)** and ranked by `stats/ranking.py` per set: cost → category RMS → page RMS → `over_pages` mean → loss, then gates, order, marginals, baseline, best-by-value, page boards, landscapes, then bar graphs a page and a summary a set. So **the unit of statistics is the drawn page**: (set, cell, object, curve). A point's numbers depend on which curves share its page; a ranking exists only where a plot set exists, and only over that set's points.

## Findings

Sev: P1 changes numbers silently or blocks the request; P2 a real limit; P3 cleanliness. Verdict: confirmed (read, line cited) or plausible.

| # | Finding | Sev | Verdict | Overlaps |
|---|---|---|---|---|
| [C1](01_coupling.md#c1) | The unit of statistics is the plot page; stats exist only through plot sets | P1 | confirmed | — |
| [C2](01_coupling.md#c2) | A curve's x span is the union of its page-mates' filled bins: same point, two numbers | P1 | confirmed | — |
| [C3](01_coupling.md#c3) | Without data the reference is the page's first curve, named by its label | P1 | confirmed | I-155 |
| [C4](01_coupling.md#c4) | Pool metrics and pool costs pool over the page | P2 | confirmed | — |
| [C5](01_coupling.md#c5) | `curves.stack` reaches the measurement; `[stats]` cannot unset it | P2 | confirmed | — |
| [C6](01_coupling.md#c6) | A ranking a plot set: no Run-wide ranking, cells band the leaderboard | P2 | confirmed | I-155 |
| [C7](01_coupling.md#c7) | A point in two cells of one set ranks twice | P2 | plausible | — |
| [C8](01_coupling.md#c8) | One (point, object) is measured once a set holding it | P2 | confirmed (cost not measured) | — |
| [E1](02_engine.md#e1) | The aggregation chain is fixed (RMS, RMS) but for `over_pages` | P2 | confirmed | — |
| [E2](02_engine.md#e2) | Rows of dicts, re-walked by every consumer; no points × objects × metrics array | P2 | confirmed | I-156 |
| [E3](02_engine.md#e3) | A point missing an object averages over what it has | P2 | confirmed | — |
| [E4](02_engine.md#e4) | Curve-reference pages are dropped wholesale when any data page exists | P3 | confirmed | — |
| [E5](02_engine.md#e5) | `ranking.py` is 1230 lines of seven jobs; overlay rows dropped by path prefix | P3 | confirmed | — |
| [E6](02_engine.md#e6) | Known: `[stats] centres` unread; detail tables' own mean | P2 | confirmed | I-192, I-156 |
| [G1](03_gaps.md#g1) | No correlations: metric × metric, object × object | P2 | — | — |
| [G2](03_gaps.md#g2) | No sensitivity: which objects constrain which quantities, which quantities matter | P2 | — | — |
| [G3](03_gaps.md#g3) | No robustness: rank intervals, stability under the method's choices | P2 | — | — |
| [G4](03_gaps.md#g4) | Profiles only of the loss, only in pairs, only as the landscape | P3 | — | — |
| [G5](03_gaps.md#g5) | Weights only per page (object glob) and metric; no groups, no regions, no de-duplication | P2 | — | — |
| [G6](03_gaps.md#g6) | No ensemble (reference-free) stage: outliers among the points themselves | P3 | — | — |
| [G7](03_gaps.md#g7) | Views are bar graphs a plot page and the landscape; the rest is tables | P2 | — | — |
| [G8](03_gaps.md#g8) | Pareto is a flag; p-value fusion is Fisher alone | P3 | — | — |

What is good and stays: the registry pattern (`metrics.REGISTRY`, `means.REGISTRY`), thresholds → hinged → `log2(1+z)` costs (V277), categories so four metrics of one kind weigh as one (V278), matched-effect marginals (V279), the method record that presenters render (V281), measured bins at 17 digits (V255), the stamp that keeps an unchanged set (V353). The redesign keeps each and changes what they are keyed by.

The design that answers these: [20 statistics, decoupled](../../design_plans/20_stats/00_Plan.md).
