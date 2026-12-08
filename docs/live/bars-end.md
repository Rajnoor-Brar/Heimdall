---
id: live-bars-end
summary: the per-page bar graphs end (round 50 P2): the strata view instead; [stats] bars, --no-stat-bars refused; a report's sections name a set's views
affects: plots-statistics, plots-summary, stats-views, commands, settings-plot, reports, first-run, model
issue: none
code: framework/runner/statstable.py, framework/runner/measure.py, framework/runner/config.py, framework/runner/cli_parse.py, framework/runner/groups.py, framework/runner/cli.py, framework/plot/figures/summary.py, framework/plot/figures/summary_tables.py, framework/plot/figures/summary_model.py, framework/runner/report_plan.py, framework/runner/report_place.py, framework/presets/default.toml, framework/schema/report.toml
---

# The per-page bar graphs end (live)

## Now holds

- **No bar graph a page** (round 50 P2.1, R42 A12): a stats pass draws a set's views and its summary, nothing under `statistics/<set>/bars/`. A set's spread over its strata is its `strata` view, `statistics/<set>/views/strata/`.
- **A set's `bars/` of before** is removed by the set's next drawing, said once: `stats: <set>: bars/ removed: a set's spread over its strata is the strata view, views/strata/ (round 50)`. `heimdall u-res stats --plan` says it would be. The set's numbers are kept; nothing is measured again for it.
- **The summary keeps its bars in TeX** (round 41): drawn from its tables, as before. `plot/figures/summary.py` lists the summary's jobs (the old `bars.py`'s summary half); `summary_tables.py` holds the numbers' helpers that `bars_page.py` held (`shown_value`, `latex_label`, `default_names`). `statstable.summary()` loads it once a process.
- **The end line** counts summaries: `stats: statistics of 18 row(s), 3 set(s), 3 summary(ies) → …`. A set whose numbers are unchanged draws again `N view(s) and the summary`, no bar graph.
- **`[stats] bars` is refused**, true or false, by `config._retired`: `[stats] bars is gone (round 50): a set's spread over its strata is the strata view, statistics/<set>/views/strata/`. The key left `run.toml`.
- **A retired flag names what took its place** (`groups.RETIRED`, read by `cli_parse.parse`; round 50 P2.1, closing I-238): `--no-stat-bars` on plot, stats and report names the strata view; `run`'s `--status`, `--cancel`, `--sync`, `--probe` and `--probe-wait` (round 47) name `heimdall runs` and `heimdall utils sites`. Any other unknown flag gets argparse's error.
- **A report's section names a stat set's views by id** (round 50 P2.2, R42 F12): `stats = [...]` takes a view's id (`duet`, `strata`, `marginals`, … `stats.views.catalogue`) beside the summary's sections. A view is a grid of its figures as the stats stage drew them under `statistics/<set>/views/<view>/` (a PDF over its PNG), copied into `figures/<NN>_<section>/`. A view the set did not draw is refused at plan time, naming the set's views (`all has no view 'duet' drawn`); an optional section passes it over. `leaderboard` and `marginals` name a view and a table both: the view where it was drawn, the table always. A view's id takes no part (`strata:table` is refused).
- **A `bars` section shows the set's `strata` view** (V593): its figures for the observables its globs name; a set without it is refused. No table a page is typeset (`report_place._bars` and `typeset.bars` are gone).
- **The default report** (`presets/default.toml`): its Leaderboard section shows `leaderboard`, `duet` and `strata` with the categories, the baseline and the head to head (`report_sources.HEADLINE`); a Marginals section after it shows `marginals` (`MARGINALS`). `--init` writes each stats section by its own title.
- **"Where it goes wrong"** in the summary leads with the `strata` view (closing I-234; `summary_model.QUESTIONS`).

## No longer holds

- `statistics/<set>/bars/<observable>.<fmt>`, a bar graph a page (V162), drawn by `plot/figures/bars.py` and `bars_page.py`, a `bar` job each.
- `[stats] bars = false` and `--no-stat-bars`, which drew a set without them (design 16 § B); `statstable.bars_off`, `bars_wanted`.
- `statstable.write_set`'s `counted` and `phase`, which counted bar graphs as they settled.
- A report's `bars` section as a TeX table a page, a row a curve and a column a metric (`report_place._bars`, `typeset.bars`, `summary.panels`), with each page's rows as a CSV under `stats/<section>/`.

## Decisions

- **V593** A set's spread over its strata is drawn once, as its `strata` view: no per-page bar graph is drawn, and a report's `bars` section shows `strata`. Supersedes V162's bar graphs. Gave up: a bar graph a page, which drew each page's numbers again beside the views that read them from the set's tables; `[stats] bars` and `--no-stat-bars`, its switch.

## Stable pages need

- `plots-statistics`: no `bars/`; the strata view in its place.
- `plots-summary`: `summary.py` and its siblings, no `bars.py`.
- `commands`: `--no-stat-bars` gone; a retired flag's refusal.
- `settings-plot`: `[stats] bars` gone (generated).
- `reports`: a section's `stats` naming views; `bars` as the strata view; the default report's Leaderboard and Marginals.
- `first-run`, `model`: nothing; their `cli.py` lost `--no-stat-bars`' context alone.
