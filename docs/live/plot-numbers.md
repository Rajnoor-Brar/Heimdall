---
id: live-plot-numbers
summary: plot reads its numbers from a stat set: which set, the legend's numbers by (point, observable), "–" where it lacks one, the lens; ♦, rank order, highlight; view figures
affects: plots-statistics, plots-sets, plots-style, plots-figures, ranking
issue: none
code: framework/runner/statstable.py, framework/runner/measure.py, framework/stats/analyses/__init__.py, framework/runner/rankcmd.py, framework/runner/plot.py, framework/runner/sweep_sets.py, framework/runner/plot_checks.py, framework/plot/mpl/backend.py, framework/schema/figure_classes.toml
---

# Plot reads its numbers from a stat set (live)

## Now holds

- **One way, stats → plot** (round 50 P1, R42 F1–F4): the stats stage runs first (A3) and writes `statistics/<set>/`; a plot page reads its curves' rows there by (point, observable) and measures nothing for its legend. The engine still measures what a page draws (its ratio, its fits).
- **Which stat set a plot set reads** (`statstable.stat_set_of`): the one its `stats` key names, `[plot.sets.<X>] stats = "<set>"`, else the stat set of its own name, else `all`. A `stats` naming no declared set (`all` and each `[stats.sets.<name>]`) is refused at plan time, naming the declared ones with the nearest.
- **What is read** (`statstable.numbers_for`): the set's `statistics.csv` (each metric's value, by `point` and `page`, the observable), `observables.csv` (each loss), `observables/<o>.csv` (each observable's board: a point's place), `ensemble.csv` (the points it flags) and `set.json`'s lens. A set not measured reads as nothing, with why.
- **`legend.metric`:** a metric's value, `"loss"` (the point's loss on that observable) or `"rank"` (its place on that observable's board in the set), after each curve's entry. On a page with data every curve gets one; with none, the first curve is the reference and gets none.
- **A point the set lacks** (a merged curve, a point measured since, a set not measured) shows "–", and the stage says one line a set: `plot: totality: 3 point(s) not in stat set all (measured 2026-12-07 14:02): shown –`. Never a number of the page's own beside the set's (F3).
- **The lens:** a page whose normalisation or window is not its set's lens names it after its number, `(loss 0.5 · drawn lens)`.
- **`legend.flag`** (default false, Z2): " ♦" after the entry of a point its set's `ensemble` analysis flags (`ensemble.csv`'s `flagged`, a point's, so on every observable). ♦ is U+2666: the page font (TeX Gyre Pagella) has no ◆.
- **`curves.order = "rank"`** (default `"document"`): the page document's `order`, the curves' indices by their places on the observable's board, the reference first and a point off the board last; mpl lists the legend so. A curve keeps its index's colour and pen.
- **`curves.highlight = N`** (default 0): the page document's `highlight`, the first N of that order; mpl draws them over the rest, which are at half their alpha.
- **A page asking nothing of its set** (no metric, no flag, document order, no highlight) is not written again: its bytes are those of before round 50 (the milestone: a real study's copy, 724 plot files, none different).
- **`class = "view"`** (`view`, `stats`): the view folder `statistics/<set>/views/<view>/` of the set its plot set reads (or `stats`), copied byte for byte into `plots/<plot set>/<name>/` after the pages; never drawn by plot (I4). A view the set lacks is said, and fails.
- **`class = "metric"` is refused** (F2) through `[figure.class]`'s `gone` in `run.toml`, naming the stats view `metric` that took its place. Its keys `metric` and `sort` are gone with it.
- **A point by its label** (round 50 P1.4, closing I-232): the stats stage labels each point of a set as a legend would, the labels of the quantities that vary over the set (`statstable.point_labels`: in the errand's quantity order, joined ", "; a tag where a value has no label; a point none varies over by its name). The labels are in `set.json` and in the set's stamp, so a quantity's label changed measures its sets again. A row's `curve` in `statistics.csv` is its label, which the summary shows; every analysis table with a point column has its label right after it (`point` then `label`; `a_label`, `b_label`, `partner_label`, `best_label`, `stats.analyses.labelled`), the names unchanged. The views draw by `label` and write `point` first in their CSVs; `heimdall u-res rank` shows labels (its `--json` keeps names, with `labels` beside them).
- **What a page shows is in its document** (F4): the labels with their numbers are written into the page document before it is drawn. A plot page has no drawing stamp (I-218), so every plot pass draws its pages again, and a `stats` pass alone draws none.

## No longer holds

- A metric figure (`class = "metric"`, `metric`, `sort`): a page of one metric per curve, measured on the page; `plot.metric_pages`, `metric_figures`.
- A page ranked itself for `legend.metric = "rank"` (`plot._page_ranks`, a `ranking.rank` call a page), and read its legend numbers from the engine's statistics of that page (`_rows_with` for the legend). A page's place and its set's could differ.

## Decisions

- **V592** A page reads its numbers from a stat set by (point, observable), never measuring them: it shows "–" and says so where the set lacks a point, and the numbers it shows are in its page document. Supersedes V160's remainder (a page's legend measured on what it draws). Gave up: a page measuring its own legend numbers, which could disagree with its set's in the last digit and in rank.

## Stable pages need

- `plots-statistics`: plot's numbers come from a stat set; which one; the "–" line.
- `plots-sets`: a set's `stats` key.
- `plots-style`: `legend.metric`'s `loss` and `rank` as the set's; `legend.flag`, `curves.order`, `curves.highlight`.
- `plots-figures`: the view class; the metric class gone.
- `ranking`: `rank` and the stat set's tables name a point by its label beside its name.
