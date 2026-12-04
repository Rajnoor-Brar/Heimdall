---
id: live-drawing
summary: drawing as jobs: one graph a pass, one forkserver pool a command, the budget, failures and stops
affects: plot-backends, plot-stage, plots-statistics, plots-summary, events
issue: none
---

# Drawing as jobs (live)

## Now holds

- **A pass's jobs** (round 41 P1.1, `framework/draw/graph.py`): a `Job` is one thing drawn or typeset. A `py` job calls a function in a worker (`Call`: a plugin file loaded there by path, or a dotted module); a `cmd` job runs one or more argv in order. It names the jobs it `needs`, the files it `writes`, its `group` (`plot:<set>`, `stats:<set>`, `report:<drawing>`) and its `cost`. Its `after`, a callable kept in the parent, adds jobs once it is done.
- **A `Graph`** refuses a duplicate id, a need that is no job, a cycle and two jobs writing one file, each naming its jobs, and checks what an `after` adds against the whole graph. Its jobs are ready by group in the order listed, the costliest first within one, ties as listed.
- **The command's one pool** (P1.2, `framework/draw/pool.py`, `pool.run(graph, workers=…)`): at most `min(jobs, cores, [plot] workers)` jobs at once, `py` and `cmd` alike, the cores this process may run on (`taskset`). A `py` job goes to one process pool the command makes at its first job and keeps for its later passes: a forkserver preloading matplotlib (Agg) and `runner.plugins`, each worker replaced after `[plot] max_tasks_per_child` jobs, every worker deaf to SIGINT. A job runs under the parent's environment and folder as they were when it started, and leaves its worker as it found them (`_page`'s RIVET variables no longer carry to the next page). A `cmd` job's argv run in order from a thread of the parent, the first non-zero exit ending it (`<program> exited <code>`, its output's tail kept). At one slot everything runs in this process, no pool made.
- **A job's files:** a `py` job's function gets its `writes` as `writes=`, each `<name>.part<suffix>`, renamed to its name when it is done; a file not made fails it (`did not write <path>`). A `cmd` job's are checked to exist.
- **The outcome:** `done` (each job's result), `failed` (why, traceback), `skipped` (the failed job each needed), `stopped`, and the groups `whole` and `incomplete`. `say_done(job, state)` is called in the parent as each settles.
- **Failures and stops** (P1.3): a job that raises fails alone; every job needing it, directly or not, is skipped, and its group is incomplete. A worker that dies breaks the pool: it is made again, and the jobs that were running are run again one at a time, each in a process of its own, so the one that kills it is failed (`its worker died (exit <code>)`) and the rest go on at full width. A stop (the parent's `should_stop()`, or a Ctrl-C, which reaches the parent alone) starts nothing more, gives running `py` jobs `[plot] stop_grace` seconds, ends running `cmd` jobs at once, and leaves every job not done `stopped`; a KeyboardInterrupt is raised again carrying the outcome.
- **The keys:** `[plot] workers` bounds every drawing a command makes (pages, bar graphs, landscapes, a summary's typesetting and pages); `[plot] max_tasks_per_child` and `[plot] stop_grace` are new (P1.2). [The reference](../reference/settings/plot.md) has their defaults.
- **Plot pages as jobs** (P2.1): `backend.jobs(cells, settings)` makes each page a `py` job (`<set>/<page>`, group `plot:<set>`, its curves its cost, `outputs(page, settings)` its writes: a file a format, the numbers beside a 1D page's, the working twins), drawn by `backend._drawn` in a worker; `backend.draw(cells, settings, say, log)` keeps its signature, lines and return as one pass over them. A page that fails leaves none of its files (it wrote under `.part` names), where before a format saved before the failure stayed. A page skipped or stopped is said as failed, with why.
- **No other pool:** only `draw/pool.py` names a process pool (`test_imports.py`, held `xfail` until the plot pages and the bar graphs are on it).
- `framework/draw/` imports the standard library and the runner's rank-0 `errors`, `plugins` and `fileio`, nothing else.

## Decisions

- **V542** Compute, then draw: what a pass draws is a graph of jobs, run through one pool a command. The order is the groups' as listed (a set finishes before the next starts), the costliest job first within one, so the long pages do not finish last.
- **V543** A job's failure is its own: what needs it is skipped and its group incomplete, the rest drawn. A dead worker remakes the pool and runs the jobs it held again alone, so only the job that kills a worker fails. A stop starts nothing, lets running drawings finish for `stop_grace`, ends commands at once, and leaves whole groups whole, so what was finished is kept and stamped and the rest is named.

## Stable pages need

- `plot-backends`: drawing as jobs: the graph, the pool, the budget, failures and stops; `_cores` is `draw.pool.cores`.
- `plot-stage`: `[plot] workers` bounds every drawing; `max_tasks_per_child`, `stop_grace`.
