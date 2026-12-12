---
id: live-stats-folders
summary: a Run's statistics/ as numbers/ and views/, flat until the errand declares a stat set of its own, then statistics/<set>/numbers and views
affects: plots-statistics, plots-summary, plots-figures, plots, outputs, housekeeping, decisions-plots, settings-plot, settings-report
issue: none
code: framework/stats/folders.py, framework/runner/measure.py, framework/stats/explorer.py
---

# The statistics folder (live)

## Now holds

- **A set's tables in `numbers/`, its views in `views/`**, its summary (summary.html, summary.pdf, summary/) beside them. numbers/ holds statistics.csv, statistics.json, set.json, stamps.json, inputs.sha256 and every analysis table.
- **Flat until a set of its own:** with `all` the only declared set, statistics/numbers/, statistics/views/ and statistics/summary.html. Once the errand declares `[stats.sets.<name>]`, each set's are in statistics/<set>/, `all`'s in statistics/all/.
- **Moved, never measured again:** the stats stage (`heimdall run`, `heimdall u-res stats`) moves a folder of the layout before (a set's tables beside its views/) into numbers/ and views/, and moves `all`'s in or out of statistics/all/ as sets come and go; each move said, `--plan` says what it would move. Readers read the layout alone: `rank` and the age line say a folder not moved yet and skip it.
- **The explorer's data** (round 57, D4; `stats/explorer.py`): numbers/ also holds `costs.csv`, a row a (point, stratum, observable, category) with its cost after `over_metrics`, to the last bit, in the chain's order; and `explorer.json`: `over_categories`, `over_objects`, each category's weight, each observable's weight as the chain used it (groups split, × `objects_by`'s factor), the set's groups, each point's loss, rank, veto and why in the recorded order, and `follows` with `why` (not when `aggregate` is not `rms`, `debias` is on, its strata are ranked apart, or either mean is not a power mean: `linear`, `rms`, `cubic`, `geometric`, `harmonic`, `min`, `max`, `power`). Each point's loss is `over_objects` of `over_categories` over them, to 1e-12 (`explorer.reweighed`). The numbers' stamp is of form 4: each set is measured again once, saying so.
- statistics/table/ (the measurement store) is where it was. `numbers`, `views`, `table` and the summary's names are no stat set's name.

## Decisions

- **D1–D3** (round 53, the developer's request of 2026-12-08): flat until a set; the summary at the top, bookkeeping in numbers/; old folders moved by the next stats.
