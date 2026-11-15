# 06 · Efficiency of the statistics compute

Source: `Prompt.md` item 6. Stage 1. **Not done: it cannot be done from this machine.** No code changed.
Read: `plot-stage`, `plots-statistics`, `live-grand-ranking`, I-156, I-148. The function lists of `stats/table.py`, `stats/ranking.py`, `runner/statstable.py` and `plot/figures/bars.py` were read; no body was profiled.

## Why nothing is measured here

The item asks for a profile of one real stats run, hotspots with timings, and duplication with `file:line`. This machine has no Himinbjorg, no stack and no work dir, so nothing can run. Anything written here as a hotspot would be a guess presented as a finding. Below is the procedure, and the suspects to confirm or drop. Each suspect is a hypothesis: none is proven.

## The pipeline, as the docs give it

1. Paint reads each page and writes `<page>.toml.stats.json`: per curve, the `measured` bins at 17 digits.
2. `stats/table.py` (`statistics_of`, `_add_metrics`) computes each metric for each curve of each page.
3. `write_statistics` writes `statistics.csv` and its sidecar, per set.
4. `statstable.write_set` then makes the bar graphs and the summary (`bars.summary_model`: the front, the leaderboard, the categories, the marginals, the baseline, the head to head), as PDF, PNG and HTML.
5. `ranking.rank` turns rows into losses. The report and `heimdall rank` call it again on the same table.

## The procedure (on the lab PC, going light)

- **Which Run.** The largest of the four already benchmarked (B1–B4): most points × pages. Decision Q6.1.
- **Where it writes.** `--stats-only` writes `statistics/<set>/` into the Run. Writing into a work dir is ask-first, and the Grand Ranking's benchmarks wrote into scratch. So: copy the Run's results folder to `~/Himinbjorg/forge/scratch/stats-profile/`, and measure the copy. The docs say a copied folder draws anywhere; with a Run that links library points, copy with links followed (see 1b).
- **Commands**, each under `taskset -c 0-5 nice -n 10`:
  - wall time by stage: `time heimdall plot <copy> --stats-only`, with the stage's own lines timestamped;
  - Python: `python -X importtime` once, then `cProfile` of the same command, sorted by cumulative time, the top 40;
  - Paint's share apart: its own pass timed (`--ranges-only`);
  - call counts of `ranking.rank`, `ranking.observations`, `table.read` and each metric function.
- **The baseline to keep:** the `statistics.csv` and sidecar of every set. A fix must leave them byte for byte.
- **One pytest session at a time, and no build:** neither is needed for a profile.

## Suspects

| # | Hypothesis | Where to look | If true, the fix |
|---|---|---|---|
| H1 | `ranking.rank` runs once per consumer on the same rows and settings: the summary's PDF, its HTML, each section, the report, `rank` | `bars.summary_model` and what it calls; `statstable.write_set` | rank once per (set, settings), pass the result |
| H2 | The bar graphs dominate: a matplotlib figure per page and per format | `bars.page`, `_page_figure` | one figure reused; fewer formats; drawn only when asked |
| H3 | `consensus_dev` rebuilds the page's per-bin median for every curve: curves² × bins | `stats/metrics.py`, `consensus_dev` | the consensus once per page, handed to each curve |
| H4 | Each metric recomputes what its neighbours did: pulls, log ratios, widths, masks | every metric's first lines; `stats/bins.py` | cached properties on the curve |
| H5 | The same curve is measured again in every set that holds it. `totality` holds every point, and named sets hold slices of the same points | `statstable.write_set`, per set | a memo keyed by the content of the curve's `measured` bins, the metric and its settings |
| H6 | The table and its sidecar are read from disk by each consumer | `table.read`, `table.sidecar` | read once per command |
| H7 | A page with `legend_metric` is read by Paint twice: the ranges pass, then the drawing | `plot._draw` | already known (`plot-stage`); measure before touching |
| H8 | Reading `stats.json` is slow: 17-digit bins for every curve of every page, as JSON | the reader of `<page>.toml.stats.json` | a binary sidecar, or reading only what the metrics on need |
| H9 | The per-metric tables average again with their own mean (I-156's `_mean`, `_ranking`, `_crossed`, `_table_of`) | `bars.py:375`, `:406`, `:461` | the engine returns them once (this is I-156's fix too) |

**On H5, a caution.** The prompt's reasoning ("many analyses use slices of the same data") is right only in part. A curve's measured bins depend on its page: `void_empty` blanks a bin empty in every curve of the page, `auto_range` trims to the page's filled bins, and `normalise` and the reference are the page's. So the same point in two sets can have two different inputs. A memo must be keyed by the bins' content, not by the point's name, or it returns one page's number for another. Pool-dependent metrics and costs (`consensus_dev`, `median`, `mad`, `minmax`) cannot be memoed per curve at all.

**Also to measure, since it may be the whole answer:** how much of the wall time is Paint. The numbers are computed in Python from bins Paint measured; if Paint's pass is most of the time, no Python fix matters, and the lever is the batch size or reading fewer pages.

## Checked since, and one hypothesis weakened

Within one drawing the rows are not written and read back. `statstable.write_set` (`statstable.py:103`) makes a set's rows once in memory, ranks them once, writes `statistics.csv` and its sidecar from them, and draws the bar graphs and the summary from that same ranking. The CSV is what later commands read: `heimdall rank` (`rankcmd.py:103`, `:180`) and the report (`report.py:1502`). So H1 holds only across commands and across sets, not inside a set's drawing, and H6 is about `rank` and `report` alone.

## A statistics store (the developer's idea, 2026-11-13)

**The idea.** A point's numbers do not change, so recomputing them at every drawing is waste. Compute every metric once per Run, keep them in one place (perhaps a database), and let each set take what it needs, in place of a `statistics.csv` per set.

**What is right in it.** Nothing that feeds the numbers changes when only a style, a title or a range changes: `x_range` and `y_range` "only show". A redraw then recomputes numbers it already has.

**What is not.** The numbers are not point-wise. A row is per page and curve (`plots-statistics`: computed "on the page, after voiding, alignment and normalisation, over the x span auto-range and gutters give"). `void_empty` blanks a bin empty in every curve of the page, `min_entries` one short in any curve, and `auto_range` trims to the bins filled across the page's curves. The reference is the page's too. So one point in two sets, beside different curves, can have two different rows. A store keyed by the point's name would hand one page's number to another.

**What follows.**
- The key is the content: the curve's measured bins, the reference's, the metric and its settings. Equal content gives an equal number wherever the curve is drawn; a changed pool gives another key, and is computed.
- Metrics and costs that read the whole page (`consensus_dev`, the `median`, `mad` and `minmax` costs) are never shared between pages.
- "One table per Run" still holds a row per page and curve. Sets become filters over it only where their pages are the same pages.
- A database: `sqlite3` is in the standard library, so it fits V1. Its locks need a file system that keeps them; a cluster's may not (I-87). The plot stage is one writer, last, which limits the risk.
- I-155 (the reference's identity as a column, a format-4 table) and I-102 (a SQLite index of provenance) want the same table changed. One format change should serve all three.

**Decided (2026-11-13).**
- **The store's shape waits for the profile.** If Paint, the bar graphs or pdflatex take the time, a store of metric values saves nothing.
- **Policy, now:** a drawing never clears statistics files it does not remake, and it skips measuring when nothing that feeds the numbers changed (the members' YODAs, the pages' pools, `[stats]`, the metrics' code). The plot stage already stamps its other derived files by a sha256 of their inputs (`plot-stage`): the same stamp serves here.

**For the profile to answer:** what share of a stats run is the metric functions (the only part a store saves), and how many of a Run's (page, curve) pairs have identical measured bins in two sets (the store's hit rate).

## What the round delivers

As asked: the top hotspots with timings; each duplication with its `file:line`; fixes ranked by the seconds each would save, with how sure that is. Then it stops for the developer's OK. No fix is in the round.

## Decisions for the gate

| Id | Question | Recommended (yes accepts it) |
|---|---|---|
| Q6.1 | Profile a copy, in scratch, of the largest benchmarked Run? | Yes |
| Q6.2 | The profile is its own audit round, run on the lab PC by a session there? | Yes |

**Answered (2026-11-13).** **Q6.1, Q6.2: changed.** The developer has Runs copied on this machine (in a `Public` folder: results with their `statistics/`, pages and reports) and they may be used as evidence. This is the design phase, so nothing is implemented and nothing is fixed.

What can be measured here, with numpy alone: reading a `statistics.csv`, `ranking.rank` on its rows, the marginals, and how many of a Run's (page, curve) rows repeat across its sets. What cannot: Paint's share, and the metric functions from measured bins, since Paint's `stats.json` files are in a work dir's cache and were not copied. So H1, H5's hit rate, H6 and H9 can be tested here; H2, H3, H4, H7 and H8 still need the stack.

**Assumptions.** A fix is accepted only if every `statistics.csv` is unchanged byte for byte. The summary's and the bar graphs' pixels may differ only where a fix says so.

**Order.** Before item 5's renderer change (Q5.1) if that is accepted: replacing `paper.py` moves the summary's cost, and a profile taken before it would be stale. Overlaps: I-156, I-148 (Paint's totals beside Python's), I-95, I-145.
