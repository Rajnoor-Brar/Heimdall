# P6 · The statistics: bars off, bars faster, items 11–12 (goal 4)

## What the numbers cost today

From I-168's profile (2026-11-15), a copy of a real study's Run: 288 points, 492 pages with statistics, under load.

| Part | Time | What it is |
|---|---|---|
| `--stats-only` | 334–368 s | the whole stats stage |
| `bars.page` | 317 s | the per-page bar graphs (matplotlib: about 11 axes built and cleared a page, about 1500 font lookups) |
| summary | 48 s | its model, its HTML, pdflatex three times, pdftoppm |
| Paint `--ranges-only` | 1.7–2.9 s | the page arithmetic, a subprocess |
| metrics | 0.9–1.2 s | `stats/metrics.py` |
| ranking | 0.1 s | `stats/ranking.py` |

The number crunching is under 1 % of the stage. **The time is in drawing.**

**Who reads the bar images (read 2026-11-30):** nobody but a person. Reports build their bars from `statistics.csv` in TeX (`report_plan.py:653`, `report_place.py:324-331`). The summary's ranking bars are TeX too (`typeset._bar`, `:338`). The plot stage's `--plan` line names `bars/` (`plot.py:371`). So switching the images off breaks no reader.

## § B · `[stats] bars` and `--no-stat-bars` (round 22, alone, first)

**Verified when:** a set measured with `bars = false` has `statistics.csv`, `statistics.json` and its summary (html, and pdf where TeX is), and no `bars/` folder. A later measure with bars on draws them, without `--restat`.

### B.1 The key and the flag (S)
- **Acceptance:**
  - `[stats] bars`: a bool, default true, in `run.toml` with its doc, regenerated into the reference.
  - `--no-stat-bars` on `plot`, `stats` and `report`, the commands whose drawings measure (`cli.HEAD_TO_HEAD`'s three, `report.py:87`). It is carried into a detached worker by `args.argv` as every flag is (`cli_plot.py:221`, `:233`).
  - The flag beats the key for that job, through `statstable.flagged` as `head_to_head` is (`cli.py:429-431`), and `--plan` says "bar graphs: off (`--no-stat-bars`)" or "(`[stats] bars = false`)".
- **Check:** `PYT tests/runner/test_statstable.py -k bars tests/runner/test_one_cli.py -k no_stat_bars`.
- **Files:** `framework/schema/run.toml` (`[stats.bars]`); `framework/runner/cli_parse.py` (three parsers), `cli.py:407-431`, `complete.py:60-61`; `measure.py:plan_lines`.
- **Seam:** the parsed configuration and the plan line.
- **Blocked by:** the gate (Q21, Q22).

### B.2 The stage honours it (S)
- **Acceptance:**
  - `statstable.write_set` passes `bars=` to `bars.draw`. With false, `draw` skips the page loop (`bars.py:1029-1035`), removes `folder` (the set's `bars/`) if present, and still makes the summary.
  - `stamp_of` adds `"bars": bool` to its body (`statstable.py:61-63`), so turning bars on re-measures that set once.
  - `progress`'s step for the bars is not shown when off.
- **Check:** `PYT tests/runner/test_statstable.py -k bars`: off gives no `bars/` and a summary; on after off redraws them; off after on removes them.
- **Files:** `framework/runner/statstable.py:150-184`, `:50-65`; `framework/plot/figures/bars.py:1018-1040`; `framework/runner/measure.py:30-104` (its counted step).
- **Seam:** `write_set` on a fixture set's rows.
- **Blocked by:** B.1.

### B.3 Docs (XS)
- **Acceptance:**
  - `docs/live/stat-bars.md`, `affects:` plots-statistics: what `bars` does, what it leaves (tables, summary, reports), the stamp.
  - The commands' reference is regenerated.
- **Check:** `PYT tests/runner/test_docs.py`.
- **Files:** `docs/live/stat-bars.md`, `docs/reference/commands.md` (generated).
- **Seam:** the docs tests.
- **Blocked by:** B.2.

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

### A.2 `bars.py` cut along its seams (M)
- **Acceptance:**
  - `bars.py` (1040 lines) is split, by what it holds, into `bars_page.py` (a page's graph), `summary_model.py` (`summary_model`, `summary_of`) and what remains. Each file is under `test_sizes`' limit, and `bars.py` is off `LEFT` (I-168's "Done when").
  - Tests reach public names only.
- **Check:** `PYT tests/runner/test_sizes.py tests/runner/test_statstable.py`.
- **Files:** `framework/plot/figures/*.py`; `statstable.CODE_FILES`; the tests reaching private names.
- **Seam:** the fast suite.
- **Blocked by:** A.1.

### A.3 Numbers in memory (S)
- **Acceptance:**
  - Within a drawing, `statistics_of(page)` reads `page.numbers` (P2.3) and not the `stats.json` file. The file is still written, for `rank` and old Runs.
- **Check:** `PYT tests/runner/test_statstable.py`; the copy's `statistics.csv` is identical.
- **Files:** `framework/runner/statstable.py:52-60`, `framework/stats/table.py:55-80`.
- **Seam:** a set's csv.
- **Blocked by:** P2.5.

### A.4 Measured, and only then vectorised (S, Q16)
- **Acceptance:**
  - The copy's stage is profiled again (`cProfile`, under a recorded load).
  - If metrics plus ranking exceed 5 % of the stage, the metrics take a page's curves as one array (curves × bins, NaN for voided). Otherwise this step closes as "measured, not needed", with the numbers in the log.
- **Check:** the profile's top 20 in the log.
- **Files:** possibly `framework/stats/metrics.py`.
- **Seam:** `tests/runner/test_stats_metrics.py`, unchanged and passing.
- **Blocked by:** A.1–A.3.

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

### C.2 Per page: leaderboard and marginals, item 12 (M)
- **Acceptance:**
  - `statistics/<set>/pages/<rel>.csv`: each point's loss on that page, ranked, from the ranking's `page_loss` stage (no new arithmetic).
  - The marginals of one page are the set's marginal rule over that page's losses.
  - `summary.html` has a page table (sortable, its top `stats.best_n`). The PDF summary has the top 10 pages' leaderboards (Q15). `legend.metric = "rank"` puts each curve's rank on its page.
- **Check:** `PYT tests/runner/test_stats_ranking.py -k per_page tests/integration/test_plot_stage.py -k rank_legend`.
- **Files:** `framework/stats/ranking.py`, `statstable.py`, `summary_model.py`, `webpage.py`, `framework/runner/plot.py` (`METRIC_LABELS`, `_with_statistics`).
- **Seam:** a set's files, and one page's legend.
- **Blocked by:** C.1.
