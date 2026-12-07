---
id: live-bars-end
summary: the per-page bar graphs end (round 50 P2): a set's spread over its strata is its strata view; [stats] bars and --no-stat-bars refused; retired flags name their successors
affects: plots-statistics, plots-summary, stats-views, commands, settings-plot
issue: none
code: framework/runner/statstable.py, framework/runner/measure.py, framework/runner/config.py, framework/runner/cli_parse.py, framework/runner/groups.py, framework/runner/cli.py, framework/plot/figures/summary.py, framework/plot/figures/summary_tables.py, framework/plot/figures/summary_model.py
---

# The per-page bar graphs end (live)

## Now holds

- **No bar graph a page** (round 50 P2.1, R42 A12): a stats pass draws a set's views and its summary, nothing under `statistics/<set>/bars/`. A set's spread over its strata is its `strata` view, `statistics/<set>/views/strata/`.
- **A set's `bars/` of before** is removed by the set's next drawing, said once: `stats: <set>: bars/ removed: a set's spread over its strata is the strata view, views/strata/ (round 50)`. `heimdall stats --plan` says it would be. The set's numbers are kept; nothing is measured again for it.
- **The summary keeps its bars in TeX** (round 41): drawn from its tables, as before. `plot/figures/summary.py` lists the summary's jobs (the old `bars.py`'s summary half); `summary_tables.py` holds the numbers' helpers that `bars_page.py` held (`shown_value`, `latex_label`, `panels`, `default_names`). `statstable.summary()` loads it once a process.
- **The end line** counts summaries: `stats: statistics of 18 row(s), 3 set(s), 3 summary(ies) → …`. A set whose numbers are unchanged draws again `N view(s) and the summary`, no bar graph.
- **`[stats] bars` is refused**, true or false, by `config._retired`: `[stats] bars is gone (round 50): a set's spread over its strata is the strata view, statistics/<set>/views/strata/`. The key left `run.toml`.
- **A retired flag names what took its place** (`groups.RETIRED`, read by `cli_parse.parse`; round 50 P2.1, closing I-238): `--no-stat-bars` on plot, stats and report names the strata view; `run`'s `--status`, `--cancel`, `--sync`, `--probe` and `--probe-wait` (round 47) name `heimdall runs` and `heimdall utils sites`. Any other unknown flag gets argparse's error.
- **The report's `bars` sections** still typeset a page's statistics as a TeX table from the set's `statistics.csv` (P2.2 changes them).

## No longer holds

- `statistics/<set>/bars/<observable>.<fmt>`, a bar graph a page (V162), drawn by `plot/figures/bars.py` and `bars_page.py`, a `bar` job each.
- `[stats] bars = false` and `--no-stat-bars`, which drew a set without them (design 16 § B); `statstable.bars_off`, `bars_wanted`.
- `statstable.write_set`'s `counted` and `phase`, which counted bar graphs as they settled.

## Decisions

- **V593** A set's spread over its strata is drawn once, as its `strata` view: no per-page bar graph is drawn, and a report's `bars` section shows `strata`. Supersedes V162's bar graphs. Gave up: a bar graph a page, which drew each page's numbers again beside the views that read them from the set's tables; `[stats] bars` and `--no-stat-bars`, its switch.

## Stable pages need

- `plots-statistics`: no `bars/`; the strata view in its place.
- `plots-summary`: `summary.py` and its siblings, no `bars.py`.
- `commands`: `--no-stat-bars` gone; a retired flag's refusal.
- `settings-plot`: `[stats] bars` gone (generated).
