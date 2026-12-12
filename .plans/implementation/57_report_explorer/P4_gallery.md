# P4 · The gallery on the shell (E-7)

**P4.1 A set's pages and the sets' index** (S).
- `runner/plot.py`'s set `index.html` (`:136-180`, V70) and `plots/index.html` (`:444`, V164) are written by `documents/html.py` in the shell's `gallery` kind: breadcrumbs, the set's links (plots ↔ summary ↔ explorer when there is one), footer; `data-figure` (lazy, S/M/L) and `data-keys` (← → between batches).
- The pages' content is today's: a section a batch, each page its image linked to its files, in the same order. Plot's own CSS strings (`plot.py:180`, `:438`) go.
- Acceptance: a set's index lists the same pages in the same order with the same links as today; every link resolves; the sets' index links each set's pages and statistics.
- Check: `pytest -q tests/runner/test_plot.py tests/runner/test_documents_html.py`; `taskset -c 0-5 nice -n 10 pytest -q tests/integration/test_plot_stage.py`.
- Blocked by: P0.

**P4.2 Live doc** (XS). `docs/live/documents.md` § The gallery. **V601:** every page Heimdall writes is the one shell (D21): documents, galleries, the explorer.
- Blocked by: P4.1.
