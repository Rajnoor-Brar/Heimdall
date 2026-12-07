---
id: live-stats-speed
summary: the stats stage's bar graphs drawn in a pool; bars.py cut in four; best points per quantity value; a page's leaderboard
affects: plots-summary, plot-backends
issue: none
---

# The bar graphs faster (live)

The per-page bar graphs this page speeds are gone (round 50, [bars-end](bars-end.md)); `bars.py`'s summary half is `summary.py`, `bars_page.py`'s helpers are in `summary_tables.py`.

## Now holds

- **The bar graphs are drawn in a pool** (round 26 A.1; superseded by live-drawing (round 41): a bar graph is a job of the command's one pool): a set's pages' bar graphs go to a process pool of `min(pages, cores of this process's affinity, [plot] workers)`, as the plot stage's pages do; each is drawn alone, so its bytes are those of a one-process drawing, and the count still moves page by page. On the copy of a real Run (495 bar graphs, PNG and PDF): every file byte-identical, the stats stage 207 s → 144 s (under a load of ~37 from elsewhere).

- **`bars.py` is cut along its seams** (round 26 A.2): `bars_page.py` (a page's bar graph), `summary_tables.py` (the summary's tables), `summary_model.py` (the summary as a document, and its files), each loaded by its path; `bars.py` draws a set and gives their public names (`page`, `summary_model`, `summary_of`, `rows_of`, `shown_value`, …) to its callers. Every file is under 800 lines, and `test_sizes.LEFT` is empty. The stats stamp's code is the four files (`statstable.CODE_FILES`), so every set is measured again once.
- **A page's rows from memory** (round 26 A.3; superseded by [stats-sets](stats-sets.md) (round 42): a number is measured once per point, observable and lens, in the store, not from a page): within a drawing, `stats/table.statistics_of` makes a page's rows from the engine's numbers in this process (`Page.computed`, the same text its `stats.json` holds, so the same numbers); `--stages stats` and an old Run read the file, which is still written (for `rank`, the stamp and old Runs).
- **Best points per quantity value** (round 26 C.1, item 11): `[stats] best_n` (default 5, at least 1). For each quantity the ranked points vary and each of its values, its `best_n` best points by loss (not vetoed), with their loss and their rank on the leaderboard (`stats.ranking.best_by_value`, a view of the ranking: nothing new computed). They are `statistics/<set>/best_by_value.csv` (since round 42 the `best_by_value` analysis's, byte for byte) (quantity, value, place, point, cell, loss, rank), the summary's **Best by value** section after the marginals (a table a quantity, a band a value), and `heimdall u-res rank AER --by-value` (with `--json`). The sidecar keeps `best_n`, which `rank` reads; `[stats]` is in a set's stamp, so a new `best_n` measures it again.
- **A marginal's best, untrimmed** (the developer's word, 2026-12-02): each marginal row holds its value's best point and that point's loss, the lowest over the value's slice with nothing trimmed (vetoed and broken points out, as from every number): `MarginalRow.best`, `best_point`. It is a column, "best loss, untrimmed ↓0", in the summary's marginal tables and in `rank` ("best ↓0"); `--json` has both fields. The Best by value tables carry the leaderboard's "Made by".
- **A page's leaderboard** (round 26 C.2, item 12; superseded by [stats-analyses](stats-analyses.md) (round 42): an observable's leaderboard is `statistics/<set>/observables/<observable>.csv`, the `observables` analysis's): `statistics/<set>/pages/<page>.csv` (place, point, cell, loss, rank), each point compared on the page by its loss there (the ranking's page losses, `stats.ranking.page_board`), with its rank on the set's leaderboard; the folder is emptied first. A page's marginals are the set's marginal rule over that page's losses (`page_marginals`). The summary's **Pages** section: a table a row a page, its `[stats] best_n` best points with their loss there (every page on the web page, sortable; in the PDF, the 10 pages where the set's leader has its highest loss), then those 10 pages' leaderboards (their first 25 points). `heimdall u-res rank AER --by-page PAGE` (a page's name, or its last part) prints its leaderboard and its marginals' headlines (`--json` the rows). `legend.metric = "rank"` puts each curve's place on its page after its entry, ranked as its set ranks (`(rank 2)`).

## Decisions

- **V492** (superseded by live-drawing (round 41), V542) A set's bar graphs are drawn in a process pool of `[plot] workers` (round 26 A.1); `write_set` and `bars.draw` default to 1, in process. Gave up: a shared canvas (V490).
- **V493** `bars.py` is cut in four, not three (A.2): `summary_model.py` alone would have held about 770 lines, near the 800 limit, so the tables went to `summary_tables.py`; the shared helpers became public names.
- **V494** A value's best points (C.1) are its ranked points by loss, compared across cells, each keeping its cell and rank; `best_by_value.csv` is not written when no quantity varies.
- **V495** A marginal row's untrimmed best (the developer's word) is the lowest loss over the value's slice, vetoed and broken points included; the terminal's header says "best ↓0".
- **V496** The summary PDF's "top 10 pages" (C.2) are those where the set's leader has its highest loss, where the best point is weakest; a page's leaderboard is cut at 25 as the set's is; `legend.metric = "rank"` ranks a page's rows alone with the set's settings.

## Stable pages need

- `plots-summary`: the bar graphs drawn by `[plot] workers` processes; its `code:` line names `bars_page.py`, `summary_tables.py`, `summary_model.py` too.
- `plots-statistics`: `pages/<page>.csv`, the Pages section, `rank --by-page`; `plots-style` (legend): `legend.metric = "rank"`.
- `plots-statistics` (the marginals): the untrimmed best column.
- `plots-statistics`: `[stats] best_n` and `best_by_value.csv`; `rank --by-value` (and the commands page).
- `plots-statistics` (`code:`) and `internals/runner` (`statstable.py`'s row): the same four files.
