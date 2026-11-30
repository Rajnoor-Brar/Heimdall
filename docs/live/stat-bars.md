---
id: live-stat-bars
summary: "[stats] bars = false or --no-stat-bars measures a set without its per-page bar graphs; the tables and summary are kept"
affects: plots-statistics, settings-plot, commands
issue: none
---

# Statistics without bar graphs (live)

## Now holds

- **`[stats] bars`** (bool, default true): whether each page's bar graph is drawn into `statistics/<set>/bars/`.
- **`--no-stat-bars`** on `plot`, `stats` and `report` turns them off for that job, whatever the key (`statstable.BARS`, a context variable `cli._main` sets around the handler; `statstable.bars_wanted` reads the flag, else the key). It is not a ranking flag: it is in no ranking's settings or method record. A detached job re-runs its own argv, so it takes the flag with no more.
- **Off, a set's measuring** writes `statistics.csv`, `statistics.json` and the summary (its ranking tables' bars are TeX, drawn from the numbers); declared `metric` figures are drawn as before. No `statistics/<set>/bars/`: the measuring clears the set's folder first. Its lines say `bar graphs off`, and `--plan` says `bar graphs: off (--no-stat-bars)` or `([stats] bars = false)`; the plot stage's `--plan` names no `bars/`.
- **The set's stamp holds whether bars were drawn** (`statstable.stamp_of`'s `bars`): a set measured without them is measured again, with no `--restat`, once they are on.

## Decisions

- **V468** The bar graphs' switch travels as its own context variable (`statstable.BARS`), not in `statstable.FLAGS`, whose entries are ranking keys and land in the ranking's method record.

## Stable pages need

- `plots-statistics`: a paragraph on the key and the flag. `commands`, `settings-plot`: generated.
