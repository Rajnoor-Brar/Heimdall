---
id: live-stats-speed
summary: the stats stage's bar graphs drawn in a pool; bars.py cut in four
affects: plots-summary, plot-backends
issue: none
---

# The bar graphs faster (live)

## Now holds

- **The bar graphs are drawn in a pool** (round 26 A.1): a set's pages' bar graphs go to a process pool of `min(pages, cores of this process's affinity, [plot] workers)`, as the plot stage's pages do; each is drawn alone, so its bytes are those of a one-process drawing, and the count still moves page by page. On the copy of a real Run (495 bar graphs, PNG and PDF): every file byte-identical, the stats stage 207 s → 144 s (under a load of ~37 from elsewhere).

- **`bars.py` is cut along its seams** (round 26 A.2): `bars_page.py` (a page's bar graph), `summary_tables.py` (the summary's tables), `summary_model.py` (the summary as a document, and its files), each loaded by its path; `bars.py` draws a set and gives their public names (`page`, `summary_model`, `summary_of`, `rows_of`, `shown_value`, …) to its callers. Every file is under 800 lines, and `test_sizes.LEFT` is empty. The stats stamp's code is the four files (`statstable.CODE_FILES`), so every set is measured again once.
- **A page's rows from memory** (round 26 A.3): within a drawing, `stats/table.statistics_of` makes a page's rows from the engine's numbers in this process (`Page.computed`, the same text its `stats.json` holds, so the same numbers); `--stages stats` and an old Run read the file, which is still written (for `rank`, the stamp and old Runs).

## Stable pages need

- `plots-summary`: the bar graphs drawn by `[plot] workers` processes; its `code:` line names `bars_page.py`, `summary_tables.py`, `summary_model.py` too.
- `plots-statistics` (`code:`) and `internals/runner` (`statstable.py`'s row): the same four files.
