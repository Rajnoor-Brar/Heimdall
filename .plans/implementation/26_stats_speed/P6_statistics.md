# P6 · The bars faster; items 11–12

From [design plan 16's P6](../../design_plans/16_mpl_only/P6_statistics.md) § A and § C, moved here 2026-11-30 (this file owns them now). Shared rules: [mpl_common.md](../mpl_common.md).

## § A · The bars faster (after P4)

### A.1 The bars on P4's canvas (M)
- **Acceptance:**
  - `bars.page` draws on P4.3's `Canvas`: one A4 figure per worker, its panels' artists cleared, fonts cached, `rc_context`.
  - The pages go to P4.1's pool, which also counts them (`counted`).
  - PNGs are byte-identical to before (Q14 of the wrap-up's gate); PDFs are compared after P4.5's font change.
- **Check:** `PYT tests/runner/test_statstable.py tests/integration/test_report_draw.py`; the copy's hashes.
- **Files:** `framework/plot/figures/bars.py:180-240`, `:1018-1040`.
- **Seam:** a set's `bars/` bytes.
- **Blocked by:** P4.3.
- **Log:** 2026-12-02, c74b7e0: not on a `Canvas` (round 25 P4.3 was not built, by its fallback: a fresh figure per page); the bar graphs go to a process pool of `min(pages, affinity cores, [plot] workers)` instead (`bars._drawn`), the count moving page by page. Test `test_the_bar_graphs_drawn_in_a_pool_are_the_same_bytes_in_the_same_order` failed first (TypeError: no `workers`), passes. Copy: all 984 bar files byte-identical to `bars_p47` (PNGs and PDFs); stats 207 s → 144 s (load ~37 from elsewhere). The plot stage's fake `_unreported` took `workers` after (512fbe2).

### A.2 `bars.py` cut along its seams (M)
- **Acceptance:**
  - `bars.py` (1040 lines) is split, by what it holds, into `bars_page.py` (a page's graph), `summary_model.py` (`summary_model`, `summary_of`) and what remains. Each file is under `test_sizes`' limit, and `bars.py` is off `LEFT` (I-168's "Done when").
  - Tests reach public names only.
- **Check:** `PYT tests/runner/test_sizes.py tests/runner/test_statstable.py`.
- **Files:** `framework/plot/figures/*.py`; `statstable.CODE_FILES`; the tests reaching private names.
- **Seam:** the fast suite.
- **Blocked by:** A.1.
- **Log:** 2026-12-02, 512fbe2: `bars.py` → `bars_page.py` (211), `summary_tables.py` (321), `summary_model.py` (~600 now), `bars.py` (91, `draw` and the public names); the tests' and `report_place`'s private names made public (`rows_of`, `shown_value`, `page_figure`, …); `CODE_FILES` takes `bars*.py` and `summary_*.py`; `test_sizes.LEFT` empty. 242 unit tests and the plot-stage and report integration tests passed (in a worktree with the committed base.toml).

### A.3 Numbers in memory (S)
- **Acceptance:**
  - Within a drawing, `statistics_of(page)` reads `page.numbers` (P2.3) and not the `stats.json` file. The file is still written, for `rank` and old Runs.
- **Check:** `PYT tests/runner/test_statstable.py`; the copy's `statistics.csv` is identical.
- **Files:** `framework/runner/statstable.py:52-60`, `framework/stats/table.py:55-80`.
- **Seam:** a set's csv.
- **Blocked by:** P2.5.
- **Log:** 2026-12-02, acaf712: `stats/table._made` reads `Page.computed.to_stats_json()` (the file's text) within a drawing, the file otherwise. Test failed first (rows None without the file), passes. Copy: the three sets' `statistics.csv` identical after a full `plot,stats` drawing (`csv_a1` vs `csv_a3`).

### A.4 Measured, and only then vectorised (S, Q16)
- **Acceptance:**
  - The copy's stage is profiled again (`cProfile`, under a recorded load).
  - If metrics plus ranking exceed 5 % of the stage, the metrics take a page's curves as one array (curves × bins, NaN for voided). Otherwise this step closes as "measured, not needed", with the numbers in the log.
- **Check:** the profile's top 20 in the log.
- **Files:** possibly `framework/stats/metrics.py`.
- **Seam:** `tests/runner/test_stats_metrics.py`, unchanged and passing.
- **Blocked by:** A.1–A.3.
- **Log:** 2026-12-02: measured, not needed. cProfile of the copy's `--stages stats --restat` (234 s wall, load ~34): `stats/metrics.py` 1.95 s, `stats/ranking.py` 0.42 s, `statistics_of` 2.3 s cumulative, against the pool's 378 s of drawing (cumulative over threads): metrics plus ranking ≈ 1 % of the stage, under Q16's 5 %.

## § C · Items 11 and 12 (after A)

### C.1 Best points per quantity value, item 11 (S)
- **Acceptance:**
  - `ranking.best_by_value(ranked, values, n)` gives, for each quantity and value, the `n` best points by loss with their loss and rank. `n` is `[stats] best_n = 5`.
  - It is written to `statistics/<set>/best_by_value.csv`, as a section in `summary.html`, and as a table in the PDF summary (Q15).
  - `heimdall rank --by-value` prints it.
- **Check:** `PYT tests/runner/test_stats_ranking.py -k by_value tests/runner/test_rank_cli.py -k by_value`.
- **Files:** `framework/stats/ranking.py`, `framework/runner/statstable.py`, `rankcmd.py`, `summary_model.py`, `cli_parse.py`.
- **Seam:** `rank` on a fixture csv → the table.
- **Blocked by:** A.2.
- **Log:** 2026-12-02, c3cd073: `ranking.best_by_value`, `[stats] best_n` (default 5), `best_by_value.csv`, the summary's Best by value, `rank --by-value`; the sidecar keeps `best_n`. Four tests failed first, pass. Copy: totality's csv written (e.g. pdf = NNPDF23lo's best 5). Then 801a4db, the developer's word: a marginal row's best point and loss, untrimmed, a column.

### C.2 Per page: leaderboard and marginals, item 12 (M)
- **Acceptance:**
  - `statistics/<set>/pages/<rel>.csv`: each point's loss on that page, ranked, from the ranking's `page_loss` stage (no new arithmetic).
  - The marginals of one page are the set's marginal rule over that page's losses.
  - `summary.html` has a page table (sortable, its top `stats.best_n`). The PDF summary has the top 10 pages' leaderboards (Q15). `legend.metric = "rank"` puts each curve's rank on its page.
- **Check:** `PYT tests/runner/test_stats_ranking.py -k per_page tests/integration/test_plot_stage.py -k rank_legend`.
- **Files:** `framework/stats/ranking.py`, `statstable.py`, `summary_model.py`, `webpage.py`, `framework/runner/plot.py` (`METRIC_LABELS`, `_with_statistics`).
- **Seam:** a set's files, and one page's legend.
- **Blocked by:** C.1.
- **Log:** 2026-12-02, bbb889f: `ranking.page_board`, `page_marginals`, `pages_of`; `pages/<page>.csv`; the summary's Pages (html every page, PDF the 10 where the leader does worst, their leaderboards); `rank --by-page`; `legend.metric = "rank"`. Four tests failed first, pass. Copy: 492 page csvs, the three summaries typeset, `statistics.csv` identical.
