---
id: rank
summary: heimdall u-res rank: a measured set's leaderboard, marginals and baseline at the terminal, a Run's tables read back, --within and --analysis, --json
code: framework/utilities/rank/rank.py, framework/core/cli/parse.py
---

# heimdall u-res rank

`rank` ranks a stat set's `statistics.csv` already measured ([plots-statistics](plots-statistics.md)), as [ranking](ranking.md) says, and draws nothing.

```bash
heimdall u-res rank Demo/jets/01_pdf --by pdf --baseline pdf=NNPDF23lo   # the leaderboard, marginals and baseline; nothing drawn
heimdall u-res rank Demo/jets                                            # a row a Run, with its serial
```

A row of `rank <A>/<E>` is a Run: its loss and its best point are over its passing points, a vetoed point (`gates = true`) counted in a `vetoed` column (JSON: `vetoed`) and never a Run's best. In a marginal's table (`By <quantity>:`), a value's mark is a `*` beside its effect, the mark itself in a line `  * <value>: <mark>` under the table, so it never widens it.

`--sets NAMES`, `--by QUANTITIES`, `--baseline q=value` (or a point's name), `--trim ALPHA`, `--head-to-head PAGE|all`, `--detail` (each point's metric values, and each marginal's key metrics), `--method` (each table's whole record, and no table), `--by-observable OBS` (one observable's board and its marginals' headlines, by its name or its last part), `--json`. It ranks with the `[ranking]` the table's sidecar carries, the flags over it. A point is shown by its label; `--json` keeps its name, with `labels` beside.

Two read the set's tables and rank nothing, so the engine's flags do not reach them: `--within Q=V …` lists the set's leaderboard rows of the points holding every value given, each at its place in the set; `--analysis ID` prints that analysis' tables as the set holds them. A quantity, a value or an analysis the set lacks is refused, naming those it has. For `<A>/<E>` the row of a Run is its points' loss over the observables every Run of the errand has; `<A>/<E>/across` reads the errand's own folder. A table of another format is refused: `heimdall u-res stats <AER> --restat` measures it again.

The terminal shortens some words to fit 80 columns (`worst page`, `± SE`, `× vs best`); on a terminal that is not UTF-8, every sign has an ASCII form, never an error. `--json` writes every number that is not finite as null, a vetoed or lossless point's `rank` too (the terminal prints "–"), and says `loss` and `best_loss` in a Run's row.

**Old names.** `[score]`, `score`, `explain score` and an old metric id are what any name a table does not know is: an unknown table, key or metric, refused wherever it is written, in an errand file, a snapshot, a plot document or a report recipe.
