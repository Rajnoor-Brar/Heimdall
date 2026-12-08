---
id: live-stratum
summary: a stat set's column `cell` is `stratum` (round 50 P8.1): the stored tables, the engine's names, rank's JSON; tables of format 5; head_to_head's "<stratum>/<object>"
affects: ranking, plots-statistics, plots-summary, glossary, decisions-statistics
issue: I-241
code: framework/stats/table.py, framework/stats/ranking.py, framework/stats/chain.py, framework/stats/order.py, framework/stats/aggregate.py, framework/stats/analyses/__init__.py, framework/stats/analyses/head_to_head.py, framework/runner/measure.py, framework/runner/rankcmd.py, framework/runner/cli_parse.py, framework/plot/figures/summary_model.py, framework/plot/figures/summary_tables.py, framework/plot/figures/views.py, framework/schema/run.toml
---

# A stat set's stratum (live)

## Now holds

- **`stratum`** is the column of a stat set's tables that `cell` was (round 50 P8.1): `statistics.csv` (`stats.table.STATISTIC_COLUMNS`), `leaderboard.csv`, `best_by_value.csv`, `observables.csv` and `observables/`, `robustness.csv`, `ensemble.csv`, `pareto.csv`, `categories.csv`, `values.csv`, the baseline's. It holds the point's stratum when the set ranks `within` (`spec.stratum`, A9), else "". The engine's names follow: `Obs.stratum`, `PointLoss.stratum`, `Ranking.strata`, `Ranking.of(stratum)`, `BaselineRow.stratum`, the analyses' `(point, stratum)` keys; `rank --json` gives `stratum` on each leaderboard row and the baseline's.
- **The order's record** says `boards: a stratum each` when strata are ranked apart.
- **The summary** bands a leaderboard and a metric's table by stratum, and its crossed table is "strata against curves".
- **A plot set's page table** (`statstable.tables`, reached by `write_set`, which only tests call) fills the column with the page's batch, as `cell` was.
- **Tables are format 5** (`stats.table.FORMAT`): one of format 4 is refused as it is read, saying `heimdall u-res stats <AER> --restat measures it again`. The numbers' stamp holds the stats code, so a set's next stats stage measures it again. A folder no stat set owns is removed only below format 4 (`measure.ROUND_42`), a plot set's measuring from before round 42, as before.
- **`head_to_head`** (`[ranking]`, `--head-to-head`) names an observable, `<stratum>/<object>` (the object's short name), or `all`; with no `within`, a row's stratum is "", so `/<object>` matches too (closes I-241).
- **No old name is read:** no reader of a `cell` column, no rename table (code.md).

## Kept as cell

- A grid's cell: a table's, a heat map's, a duet's (`[duet] cell`), the layout's, the terminal's.

## Stable pages need

- `plots-statistics`: the column `stratum` for `cell`.
- `ranking`: a flat leaderboard over every stratum; `head_to_head`'s forms.
- `plots-summary`: banded by stratum; strata against curves.
- `glossary`: **stratum** (a point's tags of the set's `within` quantities).
- `decisions-statistics`: V280 says stratum.
