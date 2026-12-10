# P3 · Plotting's off switch, documented

## The work

- **The default stays:** every stage but `report`. No code changes what a run walks.
- **The doc a user finds:** `docs/live/plot-off.md`, `affects: plots, plots-statistics, errand-file, watching`, with:
  - plot and stats off for a file: `[errand] stages = ["pre", "points", "combine", "post"]`;
  - for one configuration: its own `stages`;
  - for one job: `heimdall run … --stages pre,points,combine,post`;
  - stats alone off: `stages` without `stats`;
  - what still happens: the plot document written, the line saying how to draw later, `heimdall plot <A>/<E>/<R>` and `--stages plot,stats` to draw and measure afterwards, and a cluster's finish job following the stages;
  - its "Stable pages need": `plots` gains a section "Plots and statistics off".
- **The stages' notes** in `schema/run.toml` (`[errand.stages]`, `[cfg.stages]`) say how to leave plot and stats out, regenerated into the reference.

## Checks

- Tests:
  - each of the three forms draws no pages and measures nothing, and writes the plot document;
  - the default still draws and measures;
  - the finish job's `--stages` follows a configuration without plot.
- `tests/runner/test_docs.py`.

Blocked by: nothing. It may go with P1's round.
