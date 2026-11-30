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
- **Log:**

### A.2 `bars.py` cut along its seams (M)
- **Acceptance:**
  - `bars.py` (1040 lines) is split, by what it holds, into `bars_page.py` (a page's graph), `summary_model.py` (`summary_model`, `summary_of`) and what remains. Each file is under `test_sizes`' limit, and `bars.py` is off `LEFT` (I-168's "Done when").
  - Tests reach public names only.
- **Check:** `PYT tests/runner/test_sizes.py tests/runner/test_statstable.py`.
- **Files:** `framework/plot/figures/*.py`; `statstable.CODE_FILES`; the tests reaching private names.
- **Seam:** the fast suite.
- **Blocked by:** A.1.
- **Log:**

### A.3 Numbers in memory (S)
- **Acceptance:**
  - Within a drawing, `statistics_of(page)` reads `page.numbers` (P2.3) and not the `stats.json` file. The file is still written, for `rank` and old Runs.
- **Check:** `PYT tests/runner/test_statstable.py`; the copy's `statistics.csv` is identical.
- **Files:** `framework/runner/statstable.py:52-60`, `framework/stats/table.py:55-80`.
- **Seam:** a set's csv.
- **Blocked by:** P2.5.
- **Log:**

### A.4 Measured, and only then vectorised (S, Q16)
- **Acceptance:**
  - The copy's stage is profiled again (`cProfile`, under a recorded load).
  - If metrics plus ranking exceed 5 % of the stage, the metrics take a page's curves as one array (curves × bins, NaN for voided). Otherwise this step closes as "measured, not needed", with the numbers in the log.
- **Check:** the profile's top 20 in the log.
- **Files:** possibly `framework/stats/metrics.py`.
- **Seam:** `tests/runner/test_stats_metrics.py`, unchanged and passing.
- **Blocked by:** A.1–A.3.
- **Log:**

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
- **Log:**

### C.2 Per page: leaderboard and marginals, item 12 (M)
- **Acceptance:**
  - `statistics/<set>/pages/<rel>.csv`: each point's loss on that page, ranked, from the ranking's `page_loss` stage (no new arithmetic).
  - The marginals of one page are the set's marginal rule over that page's losses.
  - `summary.html` has a page table (sortable, its top `stats.best_n`). The PDF summary has the top 10 pages' leaderboards (Q15). `legend.metric = "rank"` puts each curve's rank on its page.
- **Check:** `PYT tests/runner/test_stats_ranking.py -k per_page tests/integration/test_plot_stage.py -k rank_legend`.
- **Files:** `framework/stats/ranking.py`, `statstable.py`, `summary_model.py`, `webpage.py`, `framework/runner/plot.py` (`METRIC_LABELS`, `_with_statistics`).
- **Seam:** a set's files, and one page's legend.
- **Blocked by:** C.1.
- **Log:**
