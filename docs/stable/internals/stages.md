---
id: stages
summary: a job's seven stages, walked in order, each a unit with one outcome; which a job runs; what a points-only run writes
code: framework/core/cli/late.py, framework/core/ui/printers/plan.py
---

# A job's stages

A job's stages are seven, in this order whatever the list's (`stages.STAGES`): `pre`, `points`, `combine`, `post`, `stats`, `plot`, `report`. `pre` and `post` run a chain's `{ before }` and `{ after }` entries ([chains](../guide/chains.md)).

Which ones is the configuration's `stages` (`[errand] stages`, or a configuration's own; left out, all but `report`), or `--stages LIST` in its place, never added to it; `heimdall plot`, `stats` and `report` read no such key, each running its own stage unless `--stages` names more of a document's (`plot`, `stats`, `report`; `points` is refused there).

Each stage is a unit (`stages.py`, which never imports `cli`) with one outcome, done (0), failed (1) or halted (6, a stop or a pause), walked by `stages.run_stages`. A failed `pre` stops the walk, since no point runs after it; any other failed stage leaves the later ones to run; the post stage runs only when every point is complete.

A halt stops before the next stage, and a pause's verdict names the stages left (`paused: 2 done, 2 left; not run: plot, stats`). A run's verdict names the stages that ran (`plot done`; a stage with no work, no combined group or no post tool, `Outcome.ran` false, is not named), or `nothing to run: … have no work here`.

The plot stage alone, by `--stages plot` or by the configuration's `stages = ["plot"]`, is a look (`session_plan.looks`, the one place it is decided): no job registered, no snapshot rewritten, `--detach` and `--queued-to` refused.

## Around the walk

A run of `--stages points` writes its Run's `config/` as any run does, so it claims its number and the next run of the configuration finds that Run; only a Slurm job running points alone (`HEIMDALL_CLUSTER_JOB`: a worker) writes none, its submission having written it (`session_plan.writes_snapshot`, V435).

A run whose stages hold `points` but no stage of its document still writes its plot document, said `plot: not drawn (no plot stage): heimdall plot <A>/<E>/<R> draws it`. `--restat` is refused when the job's stages have no `stats`.

`heimdall runs --resume` and `--again` read a job's recorded command line with today's parser; one that no longer parses is refused, not translated: `job N was started by an older Heimdall: its command line no longer parses (…)`, hint `run it anew`.

The stats stage measures before the plot stage draws, so a page reads its set's numbers; a stop reaches both. How the stats, plot and report stages measure and draw: [plot-stage](plot-stage.md).
