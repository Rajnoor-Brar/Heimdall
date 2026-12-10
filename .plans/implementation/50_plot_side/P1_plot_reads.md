# P1 · Plot reads numbers

Design: [R42](../../design_plans/20_stats/R42_stats.md) § Two drawing pipelines (F1–F4), § Where they are used (the plot side's table) (S-22); Z2. Live doc: `docs/live/plot-numbers.md` (new; V592).

The dependency is one way, stats → plot: a page reads a stat set's tables and never measures. Since round 42 the stats stage runs first (A3).

## Steps

**P1.1 Which set a plot set reads** (S, F1).
- **The rule:** a plot set reads the stat set of its own name, else `all`, else the one it names: `[plot.sets.<X>] stats = "<set>"` (new key, checked at plan time against the declared stat sets, `did_you_mean`).
- **The reader:** `framework/runner/plot_numbers.py`, one job. `numbers_for(errand, plot_set) -> SetNumbers` reads `statistics/<set>/` (its leaderboard, observables and ensemble tables) by (point, observable), or `None` with why.
- **The lens:** a page drawn otherwise than its set's lens (`curves.normalise`, its window) names that lens beside its numbers (R42: "the entry names the lens").
- Acceptance:
  - a plot set named like a stat set reads it; one with no namesake reads `all`;
  - `stats = "beams"` reads `beams`, and an unknown name is refused naming the declared ones.
- Check: `python -m pytest -q tests/runner/test_plot_numbers.py`.
- Files: `framework/runner/plot_numbers.py` (new), `framework/schema/run.toml` + generated (the developer's hunks held out), `tests/runner/test_plot_numbers.py` (new).
- Blocked by: P0.

**P1.2 The legend's numbers from the set** (M, F1, F3).
- **Today:** `legend.metric` and `"rank"` are read from the page's own engine statistics. See `plot._rows_with` (`runner/plot.py:59`), `_page_ranks` (`:72`) and `_with_statistics` (`:83`), and `_page_ranks`' own `ranking.rank` call.
- **After:** a curve's number is its (point, observable) row in the set's `observables` table: a metric's value, its loss, or its place on that observable's board. `legend.metric` gains `"loss"`.
- **A point the set lacks** shows "–", and the page says one line a set: `plot: totality: 3 point(s) not in stat set all (measured 2026-12-07 14:02): shown –`. Never a silent mix (F3, V313).
- **The page's drawing stamp** holds the numbers it shows (F4), so a re-rank redraws only the pages whose numbers moved.
- `_page_ranks`, `_rows_with` and the engine's per-page statistics for the legend go. `plot/engine/page.py` keeps measuring what a page draws (its ratio, its fits), not numbers for a legend.
- Acceptance:
  - a page's legend number equals its set's `observables.csv` row to the digits shown;
  - a point missing from the set shows "–" and the one line;
  - a re-rank that moves no page's numbers redraws no page.
- Check: `python -m pytest -q tests/runner/test_plot_numbers.py tests/runner/test_engine_legend.py tests/runner/test_legend_names.py tests/integration/test_plot_stage.py`.
- Files: `framework/runner/plot.py`, `framework/runner/plot_numbers.py`, `framework/schema/run.toml` (`legend.metric`'s doc), tests.
- Blocked by: P1.1.

**P1.3 The outlier mark, rank order, highlight, a view as a page** (S).
- **`legend.flag`:** ◆ after an entry the set's `ensemble` analysis flags on that observable. Default **off** (Z2), so no page's bytes move until a set asks.
- **`curves.order = "rank"`:** curves in their set's order on that observable. **`curves.highlight = N`:** the top N drawn last and at full alpha, the rest at `curves.alpha` × 0.5. Both default off.
- **`[plot.figures.<f>] class = "view"`** with `view = "<id>"` and `stats = "<set>"`: a page that is one of the set's view files, copied into the plot set's folder with its CSV (I4: never drawn again by plot).
- **`class = "metric"`** is refused naming the `metric` view (F2): `class "metric" is gone; a metric over a quantity's values is the stats view metric: [stats.sets.<s>] views = ["+metric:<name>:<quantity>"]`. `plot.metric_pages` (`:99`), `metric_figures` (`:247`) and `report.py:84`'s mention go.

These are plot's looks, under `[plot.legend]` and `[plot.curves]`, in `base.toml` and `schema/look.toml`.

Acceptance:
- flag on marks the copy's flagged MSHT20qed_lo curves and off changes no byte;
- order by rank lays the curves in the board's order;
- a `view` figure's file is byte-equal to the set's;
- `class = "metric"` is refused naming the view.
- Check: `python -m pytest -q tests/runner/test_plot_numbers.py tests/runner/test_look.py tests/runner/test_style_read.py tests/runner/test_key_spelling.py`.
- Files: `framework/runner/plot.py`, `framework/runner/plot_figures.py`, `framework/runner/report.py`, `framework/plot/mpl/backend.py` (order, highlight, ◆), `framework/plot/style/base.toml` (the developer's hunks held out), `framework/schema/look.toml`, `framework/schema/run.toml` + generated, tests.
- Blocked by: P1.2.

**P1.4 Points by their labels in the stat set's tables** (S, I-232).
- A stat set's row names its point (`em_MSTW08lo`), where a page named its curve by the legend label (`MSTW 2008 LO`).
- The leaderboard, head-to-head, observables' boards and the views show a point's label, made from its values as a plot set's legend makes it (`[legend] names`, round 40's `legend_label`), with its name kept in a `point` column.
- The CSVs keep both columns, `point` first.
- Acceptance: the summary and `heimdall rank` show labels; the CSVs hold `point` unchanged; I-232 closes.
- Check: `python -m pytest -q tests/runner/test_analyses.py tests/runner/test_summary_layout.py tests/runner/test_rank_cli.py tests/runner/test_quantity_labels.py`.
- Files: `framework/stats/analyses/__init__.py`, `head_to_head.py`, `observables.py`, `framework/runner/statstable.py`, `framework/runner/rankcmd.py`, `framework/plot/figures/summary_model.py`, tests.
- Blocked by: P0.

**P1.5 Live doc** (XS). `docs/live/plot-numbers.md`. **V592:** a page reads its numbers from a stat set by (point, observable), never measuring. It shows "–" and says so where the set lacks a point; its stamp holds the numbers it shows. **Supersedes V160's remainder.**
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P1.3, P1.4.
