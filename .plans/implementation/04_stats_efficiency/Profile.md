# The statistics profile (round 04, phase 1)

Taken 2026-11-15, 11:56–12:55, at `eb27e1a`, on a copy of a real study's Run in `~/Himinbjorg/forge/scratch/stats-profile/` (kept there for the later round: `work/` is a scratch work dir holding the Run's `results/` and `records/`, with no `.cache/` copied). Every command ran under `taskset -c 0-5 nice -n 10`, with every `HEIMDALL_*` root (work, results, records, cache, reports, workdirs, runs) pointed into the copy. Its scripts are in the session's scratchpad, not the repo (R8).

## 1 · The Run

288 points; 828 page configs drawn; 3 sets; 492 pages with statistics; 2316 curves measured (1152, 1152 and 12 by set); 495 bar graphs, each in pdf and png. It was chosen by A2's rule, largest in points × page configs among the Runs with statistics, from the work dir every run entry names (Implementation_Notes). The largest (480 × 9552) was being drawn by a live `heimdall plot` worker, so the next was taken.

**Load:** the machine was busy with other work throughout: a load average of 22–51 (`uptime` before and after each run below), from a Sherpa run and a plot worker that were not this session's. Times below are wall times under that load. Their shares are steadier than their seconds.

**The copy stands alone.** The first `heimdall plot <copy> --stats-only` ran under `strace -f`, tracing every open, create, rename, unlink and mkdir. No traced call names the work dir. Its `results/` copy holds no path into the work dir. The records' logs and provenance do, and no drawing reads those: `points.json` is read only for a record without a snapshot, and this one has its `plot.toml`.

## 2 · Wall time by stage

`heimdall plot <copy> --stats-only`, plain and timed: **334 s**. With each stage's function wrapped by a timer (the scratchpad's `stage_times.py`), **368.5 s**:

| Stage | Function | Calls | Seconds | Share |
|---|---|---|---|---|
| Paint's pass | `plot._paint` (`plot.py:1725`) | 1 | 1.7 | 0.5% |
| reading `stats.json` | `table.statistics_of` (`table.py:48`) less the metrics | 492 | 0.1 | 0.0% |
| the metric functions | `table._add_metrics` (`table.py:83`) | 492 | 0.9 | 0.2% |
| the ranking | `ranking.rank` (`ranking.py:483`) | 3 | 0.1 | 0.0% |
| writing the CSVs and sidecars | `statstable.write_statistics` | 3 | 0.1 | 0.0% |
| **the bar graphs** | `bars.page` (`bars.py:200`) | 492 | **317.4** | **86.2%** |
| the summary (PDF, PNG, HTML) | `bars.summary_of` (`bars.py:907`) | 3 | 47.7 | 12.9% |

Paint alone, `Paint.exe <the 492 statistics page configs> --ranges-only` in batches of 200 (`PAINT_BATCH`): **2.6 s**. It wrote every `stats.json` byte for byte as before (`diff -rq`, 0 differences). An earlier run with the same timers gave Paint 2.9 s and the metrics 1.2 s.

Imports (`python -X importtime`, cumulative): `runner.cli` 106 ms, `matplotlib` 68 ms, `numpy` 36 ms.

## 3 · Where the time goes (cProfile)

`python -m cProfile -o stats.prof framework/bin/run plot <copy> --stats-only`: 577 s profiled, 670 M function calls. In this profile cProfile's cumulative column does not hold for Heimdall's outer functions. `bars.page` is not among its records, and Heimdall's functions show a few seconds where the matplotlib calls under them show tens. So the stages above come from the timers, and this profile is read only by self time and call counts.

Self time by package: **matplotlib 377.7 s (65.5%)**, the standard library 29.9 s (5.2%), pyparsing (mathtext) 29.2 s (5.1%), PIL's PNG encoder 25.8 s (4.5%), numpy 14.0 s (2.4%), every Heimdall module under 1% each (`runner/plot.py` 2.8 s, the largest).

The top 40 by cumulative time are all matplotlib's (`stats.prof`, kept beside the copy). The heaviest, with their call counts:

| Function | Calls | Cumulative (s) |
|---|---|---|
| `axis._get_tick` | 63 422 | 80.4 |
| `axis._update_ticks` | 97 416 | 68.7 |
| `Figure.add_axes` | 5 412 | 62.2 |
| `Axes.clear` | 5 412 | 49.6 |
| `Axis.set_ticks` | 5 412 | 39.5 |
| `Axes.barh` | 25 283 | 32.7 |
| `backend_pdf.output` | 1 013 430 | 30.2 |
| `lines.Line2D.__init__` | 190 369 | 28.4 |
| `font_manager.findfont` | 754 800 | 26.8 |
| `image.imsave` (PIL `save`) | 565 | 26.4 |

So a bar graph page makes about 11 axes (5412 for 492 pages), each built and cleared afresh, and looks up a font about 1500 times.

Call counts the plan names: `ranking.rank` 3 (once a set), `ranking.observations` 3, `table.read` 0, `bars.summary_model` 3, `bars._page_figure` 202, every metric function 2316 (one a curve; `log_ratio` 9264, `deviance` 4632), `consensus_dev` 0.

## 4 · The audit's suspects

| | Suspect | Verdict | Numbers |
|---|---|---|---|
| H1 | ranking once per consumer | refuted within a drawing | `ranking.rank` 3 calls for 3 sets, 0.1 s (`statstable.py:174`); across commands (`heimdall rank`, the report) not measured |
| H2 | the bar graphs dominate | **confirmed** | `bars.page` 317.4 s, 86.2% (`bars.py:200`); matplotlib 65.5% of all self time; 11 axes a page built and cleared, `add_axes` 62 s profiled |
| H3 | `consensus_dev` curves² × bins | not measured | 0 calls: not among this Run's metrics (`metrics.py:570`) |
| H4 | metrics recompute their neighbours' work | refuted as a cost | all metric functions 0.9–1.2 s, 0.2–0.4% (`table.py:83`) |
| H5 | the same curve measured in every set | true, and not worth it | 2316 of 2316 pairs share their bins with a pair in another set (1152 distinct), but the metrics they would save take under 1 s |
| H6 | the table read by each consumer | refuted within a drawing | `table.read` 0 calls (`table.py:201`); across commands not measured |
| H7 | `legend_metric` read twice by Paint | not measured | `--stats-only` draws no page; this Run sets no `legend_metric`; Paint's whole pass is 1.7–2.9 s |
| H8 | reading `stats.json` is slow | refuted | 0.1 s for 492 files (`table.py:48` less `_add_metrics`) |
| H9 | per-metric tables average again | not measured separately | inside the summary's 47.7 s; `bars._mean`, `_ranking`, `_crossed`, `_table_of` (`bars.py:287`, `:376`, `:408`, `:463`) have no records in this profile |

## 5 · The store's two numbers

- **The metric functions' share:** 0.2–0.4% (0.9–1.2 s of 336–368 s).
- **The (page, curve) pairs whose measured bins hash equal in two or more sets:** 100% (2316 of 2316; 1152 distinct). Here `totality` and a named set hold the same pages, and the third set holds 12 of them. From the scratchpad's `shared_bins.py` over every page's `stats.json`, each curve's `measured` bins hashed as float64.

A store would save at most half of the metric time, under 1 s a drawing: **not worth building** for this Run.

## 6 · The fixes, ranked by measured saving

Nothing is fixed. Each saving is of a 334–368 s `--stats-only`, under load.

1. **The bar graphs in parallel processes** (`bars.draw`'s loop over `page`, `bars.py:924`). The pages are independent. With k workers the saving approaches (1 − 1/k) × 317 s, about 250 s at k = 4, bounded by the machine's cores and its memory (matplotlib about 100 MB a worker, not measured). **Fairly sure:** the 317 s is measured, and the scaling is not. **Check:** every bar graph's PNG byte for byte, and each PDF equal once its creation date is fixed (`metadata={"CreationDate": None}`).
2. **One figure and its axes made once for a page layout and reused**, rather than ~11 axes built and cleared on each page (`bars._page_figure`, `bars.py:169`). `add_axes` and `clear` are 62 of 577 s profiled, about 11%, so about 35 s. **Less sure:** profiler overhead falls unevenly, and reused axes must be reset fully. **Check:** as in 1.
3. **Bar graphs drawn only when asked, or in one format** (each is pdf and png now). The PDF backend's output is 30 s profiled and PNG encoding 26 s, so dropping one format saves about 20–35 s. **Sure of the size, but it changes what a user gets:** the developer's call. **Check:** the format kept, byte for byte.
4. **The font lookup cached** (754 800 `findfont` calls, 26.8 s profiled, about 15 s): one `FontProperties` a style, reused. **Less sure:** matplotlib caches part of it already. **Check:** as in 1.
5. **The summary** (47.7 s, 12.9%): round 05a replaces the matplotlib summary with LaTeX. Measure it after 05a, not fix it here.
6. **Not worth it:** the store (H5, under 1 s), Paint's pass (1.7–2.9 s), reading `stats.json` (0.1 s), the ranking (0.1 s).

**Afterwards:** the copy's statistics, after five drawings, are byte for byte those of its first (`today.sha256`, `sha256sum -c`: 6 OK). Its `statistics.csv` files equal the work dir's own (`baseline.sha256`: 3 OK). Their sidecars differ from the work dir's only in the method record's wording, which round 02 changed after the Run was last drawn (the numbers' fields are equal).
