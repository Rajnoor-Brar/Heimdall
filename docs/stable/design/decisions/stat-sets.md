---
id: decisions-stat-sets
summary: why statistics are measured once and drawn as views: the stamps, stat sets apart from plot sets, the ensemble, the ranking chain, analyses, forms and views
---

# Decisions: stat sets and views

The older statistics and ranking decisions: [statistics](statistics.md).

- **V468** The bar graphs' switch travels as its own context variable (`statstable.BARS`), not in `statstable.FLAGS`, whose entries are ranking keys and land in the ranking's method record.
- **V492** A set's bar graphs are drawn in a process pool of `[plot] workers` (round 26 A.1); `write_set` and `bars.draw` default to 1, in process. Gave up: a shared canvas (V490). Superseded by V542.
- **V493** `bars.py` is cut in four, not three (A.2): `summary_model.py` alone would have held about 770 lines, near the 800 limit, so the tables went to `summary_tables.py`; the shared helpers became public names.
- **V494** A value's best points (C.1) are its ranked points by loss, compared across cells, each keeping its cell and rank; `best_by_value.csv` is not written when no quantity varies.
- **V495** A marginal row's untrimmed best (the developer's word) is the lowest loss over the value's slice, vetoed and broken points included; the terminal's header says "best ↓0".
- **V496** The summary PDF's "top 10 pages" (C.2) are those where the set's leader has its highest loss, where the best point is weakest; a page's leaderboard is cut at 25 as the set's is; `legend.metric = "rank"` ranks a page's rows alone with the set's settings.
- **V504** Landscape choices: axes from the run's values; the ranked points mapped, the vetoed apart; a log axis triangulated in log10; `viridis_r`; images web-only in the summary; the stamp says whether one was drawn. Triangulation superseded by V559.
- **V506** The side profiles are the ranked points' own (P7c.4, 2026-12-02, the developer's word on mean and worst). Until then the best curve was the Marginals' untrimmed `best`, which counts vetoed points, so it could fall below every cell of the map.
- **V507** The mean is arithmetic, over the ranked points (the developer's choice). Gave up: the geometric mean; counting vetoed points.
- **V545** Two stamps. The numbers' stamp holds no look, so a look, a format or a drawing choice measures nothing again; a drawing's stamp is its inputs' stamps, its sliced resolved look, its formats and its code, and a job is given only the look it hashes.
- **V546** `--redraw` draws every stats drawing again and measures nothing unchanged; plot's pages stay cleared and drawn again each time (G7), so it is stats' alone.
- **V547** A number belongs to (point, observable, lens), measured from the curve and its reference alone, never from a page's span or its mates. Supersedes V160 (a curve's numbers as its page draws it, over the page's x span). Gave up: a page's numbers equal to its table's where page-mates widen the span.
- **V548** One measurement per (point, observable, lens), content-addressed by what it is made from, measured as one pool job a point; the Run table holds intrinsic metrics only. Gave up: measuring a page's curves where the page is read, beside its drawing.
- **V549** Stat sets are apart from plot sets, and stats runs before plot: `all`, `[stats.sets.<name>]`, `like` borrowing a plot set's points; `[stats] sets` is a list (computed) or a table (declared, `compute` choosing). Gave up: one key for both, which TOML cannot hold.
- **V550** The ensemble is a set's diagnostic: a leave-one-out median of its other points, its metrics shown and never in a cost or a loss (K6, I7). Gave up: ranking an observable with no data at all.
- **V551** The ranking is a chain of four registry means with their weights (cost, over metrics, over categories, over observables); a group is a split weight, not a step; the defaults are the old ranking to the last bit. Gave up: a vectorised chain (it rounds otherwise) and an over-groups step.
- **V552** An analysis is a registry entry, a pure function of the ranked set to its tables; every one whose inputs exist is computed, a set's `analyses` narrows. Gave up: a figure computing its own numbers.
- **V553** The duet matrix's axis split: R's quantities on two axes nearest 8–12 panels each; past 12 on both, the fewest-valued quantity averaged and said. Gave up: a panel axis per quantity.
- **V555** A statistics folder of an older format that no stat set owns is removed by the stage, and skipped by its readers until then (round 44 P0.3, Y2). Gave up: leaving it for `--restat`, which writes only the sets' folders, so `rank` failed on it for good.
- **V556** The analyses that need scipy and statsmodels use them (in the base, imported in a function); type-II sums are nested least squares on statsmodels' design. A pair with empty strata keeps ANOVA's estimate over those it has, its empty strata counted. Gave up: numpy reimplementations; "not estimable".
- **V557** One range rule for every colour scale, `scale.range_of`: a least spread per kind, centred on the values, the widening said; ±10 % for equal values. Supersedes each scale's own (a heat map's ±10 %, a sweep's ±1, the landscape's +1). Gave up: each scale its own min → max.
- **V558** (K8) A form draws a table and computes nothing; a view is a composition of forms. `contour` is the only form that computes (its field), and a histogram's bins are its analysis's, drawn by `steps`. Gave up: a drawer per page with its statistics inside.
- **V559** Two quantities are a heat grid by default, a cell per sampled pair and a hatched cell where none is; `contour` is asked for. Supersedes V504's triangulation. Gave up: filled contours over a sweep, which colour space nobody computed.
- **V560** Views are data: `views.toml` holds every view, a set's `views` replaces or edits the defaults, and a default that cannot run is left out with why, never an error. Gave up: a drawer a page choosing its own figures, and a `[views]` table of on and off switches.
- **V561** The summary is laid out by its questions, each answered by views and their tables; the PDF holds what fits, the web page all. The landscape is the `duet` view. Gave up: a section a drawer, and a landscape figure beside the duet's.
- **V592** A page reads its numbers from a stat set by (point, observable), never measuring them, showing "–" where the set lacks a point. Supersedes V160's remainder. Gave up: a page measuring its legend numbers, which could disagree with its set's in the last digit and in rank.
- **V593** A set's spread over its strata is drawn once, as its `strata` view; a report's `bars` section shows it. Supersedes V162. Gave up: a bar graph a page, drawing again numbers the views read from the set's tables; `[stats] bars` and `--no-stat-bars`.
- **V594** `cct` and `tippett` aggregate only metrics with a null, a set naming another refused; `band_depth` is pooled, depending on the set's points. Gave up: a threshold cost combined as a p-value, which no null backs; `band_depth` against a fixed reference sample.
- **V603** A duet's contour is its pair's page alone: `[duet] form` draws a pair of numbers as a contour; the overview and the matrix stay grids, unreadable as contours at 10 facets a row. A pair without one number a value falls back to the grid, said, never refused.
- **V607** A statistics folder is flat until a set of its own; a set's tables are in `numbers/`, its views in `views/`, its summary beside them; an older layout is moved by the next stats stage, never measured again. Gave up: a set's bookkeeping beside its summary.
- **V611** The views' layout is look (round 52): every size, text, marker and line a `[layout]` key of stats' look, none a form's own; a view's own `[view.<view>]` over it, in that view's stamp alone. Text measured once drawn, wrapped, shrunk, then cut, and said; never clipped unsaid.
- **V612** One file a view: a view of many pages writes one `<view>.pdf` of every page, an image a page and one CSV naming the pages, so the summary and a report take page N of the one PDF. Gave up: a PDF a page.
