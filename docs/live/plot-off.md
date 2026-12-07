---
id: live-plot-off
summary: plot and stats are on by default; how to leave them out per file, per configuration or per job, and what still happens
affects: plots, plots-statistics, errand-file, watching
issue: none
code: framework/schema/run.toml, framework/runner/stages.py, framework/runner/session_plan.py
---

# Plots and statistics off (live)

## Now holds

- **On by default** (round 49, design 23 gate item 9: the developer's choice): a run walks every stage but `report`, so it draws its pages (`plot`) and measures them (`stats`).
- **Turning them off**, by the stages a run walks (`[errand] stages`, `schema/run.toml`):

  | For | Write |
  |---|---|
  | every configuration of an errand file | `[errand]` `stages = ["pre", "points", "combine", "post"]` |
  | one configuration | its own `stages = ["pre", "points", "combine", "post"]` |
  | one job | `heimdall run … --stages pre,points,combine,post` |
  | statistics alone | `stages` without `"stats"`: pages drawn, nothing measured |

  The stages always run in their own order, whatever the list's. `--stages` replaces the file's list for the job; it never adds to it.
- **What still happens:** the Run's plot document (`results/<A>/<E>/<R>/plot.toml`) is written, and the run ends saying `plot: not drawn (no plot stage): heimdall plot <A>/<E>/<R> draws it`. Later, `heimdall plot <A>/<E>/<R>` draws the pages, and `--stages plot,stats` draws and measures. On Slurm the finish job runs the configuration's stages after its points, so it draws nothing either.
- **A list without `post`** writes no document at the run's end: the document is written by the run that ends its post stage, or by `heimdall plot` (`stages._undrawn`).

## Stable pages need

- `plots`: a section "Plots and statistics off" with the table and what still happens.
- `plots-statistics`, `watching`: link to it.
- `errand-file`: `stages` among the keys a user turns plotting off by.
