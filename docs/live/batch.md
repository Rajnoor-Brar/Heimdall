---
id: live-batch
summary: a plot set's page folder is a batch, no longer a cell (round 50 P5, R42 Q1): code, messages, keys' docs; a report section's cells is batches; no path or stored name moves
affects: sweeps, reports, plots-sets, glossary, plots, paths, decisions-plots
issue: none
code: framework/runner/sweep_sets.py, framework/runner/plot_pages.py, framework/runner/plot.py, framework/runner/plot_figures.py, framework/runner/plot_checks.py, framework/runner/report_plan.py, framework/runner/config_check.py, framework/schema/report.toml, framework/schema/run.toml, framework/schema/figure_classes.toml
---

# A batch, not a cell (live)

## Now holds

- **A batch** (round 50 P5, R42 Q1, A17): the points a plot set (or `plot_points`) draws on one page folder, a combination of its page axes' values, `plots/<set>/<batch>/<object>`. The word in the code (`sweep_sets.Batch`, `set_batches`, `plot_figures.Page.batch`, `report_plan.batch_label`, `backend.jobs(batches, …)`), in what the stages say (`set m ([plot]): 2 batch(es), 4 curve(s)`, `no sets: 2 batch(es) by plot_points`, `… on 1 of 1 batch(es)`) and in the keys' docs (`<batch>/<object>`, `<batch>-1`).
- **A report section's `batches`** (`schema/report.toml`) takes the globs `cells` took. `cells` is refused before the schema would call it unknown (`config_check.RENAMED`): `a section's cells is batches (round 50): a set's page folders are its batches`, hint `batches = ['18x275']`. P6's script rewrites it.
- **`{batch}`** is what a page text cites for its batch's text (`plot_figures.PLACEHOLDER`, V66; `plot_checks.texts_of`). `{cell}` is refused naming it, as an errand file's texts are checked at plan time and as an old Run's document is drawn (`plot_checks.refuse_renamed`, `plot_figures.RENAMED`): `a page text cites {cell}, which is {batch} (round 50)`; P6's script rewrites it inside the strings of `[plot]` and the quantities' labels, never in a comment (the developer's word, 2026-12-08).
- **Nothing on disk moves:** a Run's folders, page names and the store keep their paths; an identity's and a seed's parts hold no "cell".

## Kept as cell

- **A stored name:** the `cell` column of a stat set's tables (`statistics.csv`, `leaderboard.csv`, `best_by_value.csv`, `observables/`, `robustness.csv`, `stats.table.STATISTIC_COLUMNS`), and the rows' `"cell"` key that writes it. In a stat set it is the point's stratum when the set ranks `within` (`spec.stratum`), else empty: not a batch. The ranking's `PointLoss.cell`, `Obs.cell`, `Ranking.cells` and the analyses' `(point, cell)` keys follow that column.
- **`head_to_head`'s `"<cell>/<object>"`**: it matches a row's `cell` and object, the stored column above.
- **A grid's cell:** a table's (`document.Cell`, `typeset`, `webpage`, `forms/table.py`), a heat map's and a view's (`forms/grid.py`, `contour.py`, `backend.LAYER["cells"]`, `[duet] cell`), the layout's and the report's panel cells, the terminal's (`watch`, `house_render`, `rankcmd._grid`), a CSV's.

## Stable pages need

- `glossary`: **batch** (a plot set's page folder, R42 Q1) for **cell** in that sense; a cell is a grid's.
- `sweeps`, `plots-sets`: "page cell" → batch; `<batch>/<object>`.
- `reports`: a section's `batches`.
- `plots`, `paths`: `{batch}` among a page text's placeholders, for `{cell}`.
- `decisions-plots`: V66's `{cell}` is `{batch}` (round 50).
