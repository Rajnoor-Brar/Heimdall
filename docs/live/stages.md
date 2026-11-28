---
id: live-stages
summary: A job is seven stages walked in order, each a unit with one outcome; the plot stage draws, and the stats stage measures.
affects: model, run-flow, plot-stage, plots, plots-statistics, reports, glossary, everyday
---

# The stages as units (live)

## Now holds

- A job's stages are seven, in order: `pre`, `points`, `combine`, `post`, `plot`, `stats`, `report`. `heimdall run` runs all but `report` unless told otherwise; `[plot] make_report = true` adds `report` after the plot stage.
- Each stage is a unit (`framework/runner/stages.py`) that gives one outcome: done (0), failed (1) or halted (6, a stop or a pause). `run_stages` walks them in order. A failed `pre` stops the walk, since no point runs after it; any other failed stage does not stop the later ones. A halt stops the walk before the next stage, and a pause's verdict names the stages it leaves: `paused: 2 done, 2 left; not run: plot, stats`.
- The plot stage draws the pages and measures nothing: it writes no `statistics/`. The stats stage measures what the plot document defines (`framework/runner/measure.py`): Paint reads the pages for their numbers alone (`--ranges-only`), into each set's `statistics/<set>/`, then the metric figures are drawn from those numbers. A set whose inputs are unchanged since it was measured is kept, as before.
- A Run's numbers are the same as when the plot stage measured them in its own pass: on the fixture Run, the 89 files of `statistics/` and `plots/` are byte for byte those of the drawing before the split, `plots/index.html` included (the stats stage rewrites it, so a set links its statistics).
- In one drawing, a plot document's stages are sections of their own: `plotting`, `measuring`, `reporting`, each its own block in the view and the run log. `measuring` is a stage word of `heimdall runs --state` too.
- `heimdall plot RUN` runs the plot and stats stages (the stats stage left out with `--no-stats`), then the report when its document's `[plot] make_report` asks.

## No longer holds

- The plot stage measures the pages in the same Paint pass that draws them (`[plot] statistics`), or calls the statistics pass itself when `[stats]` gives keys of its own.
- `heimdall run`'s `--stages` names five stages.

## Decisions

- **V407** A job's stages are units with one outcome each (done, failed, halted), walked in order; only a failed `pre` stops the walk. `stages.py` never imports `cli`.
- **V408** The plot stage never measures, and the stats stage never draws a page: measuring after drawing costs one more Paint pass (`--ranges-only`), about 2–3 s of a statistics pass, and the numbers do not change.

## Stable pages need

- Nothing yet: this session's order lets the stable pages change with the code, at the round's last step.
