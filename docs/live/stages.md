---
id: live-stages
summary: A job is seven stages walked in order, each a unit with one outcome; the plot stage draws, and the stats stage measures.
affects: model, run-flow, plot-stage, plots, plots-statistics, reports, glossary, everyday
---

# The stages as units (live)

## Now holds

- A job's stages are seven, in order: `pre`, `points`, `combine`, `post`, `plot`, `stats`, `report`. `heimdall run` walks the configuration's `stages` (`[errand] stages`, or a configuration's own; left out, all but `report`), in this order whatever the list's. `heimdall plot`, `stats` and `report` do not read the key.
- Each stage is a unit (`framework/runner/stages.py`) that gives one outcome: done (0), failed (1) or halted (6, a stop or a pause). `run_stages` walks them in order. A failed `pre` stops the walk, since no point runs after it; any other failed stage does not stop the later ones. A halt stops the walk before the next stage, and a pause's verdict names the stages it leaves: `paused: 2 done, 2 left; not run: plot, stats`.
- The plot stage draws the pages and measures nothing: it writes no `statistics/`. The stats stage measures what the plot document defines (`framework/runner/measure.py`): Paint reads the pages for their numbers alone (`--ranges-only`), into each set's `statistics/<set>/`, then the metric figures are drawn from those numbers. A set whose inputs are unchanged since it was measured is kept, as before.
- A Run's numbers are the same as when the plot stage measured them in its own pass: on the fixture Run, the 89 files of `statistics/` and `plots/` are byte for byte those of the drawing before the split, `plots/index.html` included (the stats stage rewrites it, so a set links its statistics).
- A compare figure is drawn once a job: by `heimdall run` of one configuration after its plot stage, by a sweep of runs after its last configuration, by `heimdall plot` after its last target; each from the last document whose configuration it names. One whose configurations are not all complete says it waits, as before.
- In one drawing, a plot document's stages are sections of their own: `plotting`, `measuring`, `reporting`, each its own block in the view and the run log. `measuring` is a stage word of `heimdall runs --state` too.
- `heimdall plot AE|AER… [--with FILE] [--keep style]` takes the target forms `heimdall stats` takes, and nothing else: no CONFIG, no configuration, no `--across` (the target `<A>/<E>/across`), no `--plot`, no `--style-sync`, no `--set`. A Run with no plot document gets one written from its snapshot, said on stderr.
- `--with FILE` gives this drawing FILE's style: an errand file's `[plot]`, `[stats]` and `[ranking]` as a run of the document's configuration writes them (for an errand's own document, its `[plot.across]` sets and `[from]`), or a plot file's `[plot]` alone. `--keep style` writes that style into each document, what each Run knows left as it is (`kept    <A>/<E>/<R>: [plot].titles, …`; `same`; `left` with why, and then nothing is drawn); with `--plan`, `would keep …` and nothing written. `--keep style` without `--with` is refused: `--keep style keeps a --with file's style`.
- A job names an errand's own document `<A>/<E>/across`, so its `heimdall runs --again` and its stop line give a target that names it.
- `heimdall stats AE|AER… [--sets S] [--restat] [--plan] [--detach]` runs the stats stage of each plot document named, and draws no page. A target is a Run `<A>/<E>/<R>`, an AE `<A>/<E>` (each of its Runs, in serial order), `<A>/<E>/across` (the errand's own document) or a folder holding a `plot.toml`. A set whose inputs are unchanged is kept unless `--restat`. `--plan` says each set and whether it is kept (its stamp newer than the document and the points' YODA files) or measured, and reads nothing. On a terminal, or with `--detach`, it is a job of its own, of kind `stats`, at the stage `measuring`.
- An AE with no Runs is refused: `<A>/<E> has no Runs under results/`, hint `heimdall run <A>/<E> makes one`; a YODA or ROOT file is `not a Run`, hint `heimdall overlay`.
- `[errand] draw = [sets]` (or a configuration's own) is the sets its Run draws, written as the document's `[plot].draw`; left out, every set.
- The report stage builds the Run's report (into reports/, as `heimdall report <A>/<E>/<R>` does) after the plot and stats stages have let the drawing lock go, whenever it is a stage of the job: after a page failed, or a drawing narrowed by `--points` or `--sets`, it says `report: skipped, …` and builds none.
- `--stages LIST` on `run`, `plot` and `stats` names the stages of this job, in their order whatever the list's, in place of the default: on `run`, the configuration's `stages`; on `plot` and `stats`, the command's own one. `heimdall plot RUN` draws and measures nothing; `heimdall plot RUN --stages plot,stats,report` draws, measures and builds the report, each a section of one drawing. On `plot` and `stats`, a stage that is not a plot document's (`points`) is refused.
- `heimdall plot RUN` without the stats stage says how old each set's numbers are: `stats: kept as measured <when> (heimdall stats measures again)`.
- `--restat` is on `run`, `plot` and `stats`, and is refused when the job's stages have no `stats`: `--restat measures again, and this job's stages have no stats`.
- `run --stages pre` (or `post`) alone refuses a configuration with no such tools; in a sweep of runs, such a configuration is skipped. `--rerun` with it runs the stage again.
- A run whose stages hold `points` and `post` but no stage of its document still writes its plot document, and says `plot: not drawn (no plot stage): heimdall plot <A>/<E>/<R> draws it`. A cluster's finish job runs the configuration's stages after its points.
- A run of `--stages points` writes its Run's config/ (the snapshot and `baseline.toml`) as any run does, so it claims its number and the next run of the configuration finds that Run; a cluster's points task (`HEIMDALL_CLUSTER_JOB` set) writes none, its submission having written it (`session_plan.writes_snapshot`, V435).
- `heimdall runs --resume` and `--again` parse a job's recorded command line with today's parser first; one that no longer parses is refused, not translated: `job <N> was started by an older Heimdall: its command line no longer parses (<why>)`, hint `run it anew: heimdall <command> <target>`.
- `heimdall stats` takes `--head-to-head` as `plot` does.
- `heimdall report SOURCE… --stages plot,stats,report` runs each source's plot and stats stages first, then builds the report as `heimdall report` does; with a failed page or set, no report. Left out, `report` builds alone, as before.
- `[plot] legend_metric` and a metric figure's `metric` take any of a statistics table's numbers or the registry's metrics (`stats/metrics.py`), filled when the schema loads (`"registry"` among its `choices`); `heimdall explain plot.legend_metric` lists them. A registry metric is measured for the legend from Paint's measured bins, and named by its registry title.

## No longer holds

- The plot stage measures the pages in the same Paint pass that draws them (`[plot] statistics`), or calls the statistics pass itself when `[stats]` gives keys of its own.
- `heimdall run`'s `--stages` names five stages.
- Each configuration's plot stage of a sweep draws every compare figure naming it that is complete (three configurations, three drawings).
- `run --only`, `--no-plot`, `--no-stats`; `plot --stats-only`, `--no-stats`, `--replot`: unknown options. `[heimdall.<command>]` keys of them are unknown options too. `--style-sync`, `--replot`, `plot --across`, `plot --plot FILE`, `plot CONFIG [CONFIGURATION]`: gone, as above.
- `heimdall plot RUN` measures after drawing.
- `[errand] plot` and `stats` (true, false or a list of sets), a configuration's `plot` and `stats`, `[plot] statistics` and `[plot] make_report`: each is an unknown key now. A list once given to `plot` is `draw`; one given to `stats` is the document's `[stats].sets`.

## Decisions

- **V435** A points-only run writes its snapshot: it ran the Run's points, so the Run is its; only a cluster's points tasks skip it, where the submission wrote it and N tasks would write it at once.
- **V407** A job's stages are units with one outcome each (done, failed, halted), walked in order; only a failed `pre` stops the walk. `stages.py` never imports `cli`.
- **V408** The plot stage never measures, and the stats stage never draws a page: measuring after drawing costs one more Paint pass (`--ranges-only`), about 2–3 s of a statistics pass, and the numbers do not change.
- **V410** `[errand] stages` is the one key that chooses a run's stages; the per-configuration set pick stays, as `draw`, since sets are defined once for a file and drawn by the configurations they fit. A per-configuration list of measured sets is gone: `[stats].sets` says it for the file.
- **V411** One selector: `--stages` replaces the default, never adds to it, and each of `plot`, `stats` and `report` runs its own stage by default, so a command does one thing unless told more.
- **V412** `--with FILE` takes an errand file as well as a plot file: restyling Runs from the errand file that made them is the use `--style-sync` had in every work dir, and it reads that file's style tables alone (its configurations only to find the document's own).
- **V409** `heimdall stats` is a command again, of the stats stage alone; a set's numbers are measured again only when its inputs changed or `--restat` says so (the old `plot --stats-only` measured every set every time).

## Stable pages need

- Done with round 04's last step: the guide and internals pages name `stages`, `draw`, `--stages`, `heimdall stats`, `--with` and `--keep style`; the decision rows the round replaced (V166, V262, V311, V312, V315, V332, V354, V355) each name the V id that replaced them. What is left to crystallise is this page's Now holds and Decisions.
