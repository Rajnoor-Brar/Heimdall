---
id: live-concurrency
summary: concurrent sessions and cores: a point re-checked under its lock, --here beside a live submission, the prepare wait, usable cores, core_weight, the bus's writers
affects: scale, run-queue, cluster
code: framework/runner/execute.py, framework/runner/site.py, framework/runner/events.py
issue: none
---

# Concurrency and cores (live)

## Now holds

- **A point is read again under its lock** (round 45 P1.1, the concurrency audit's K1). `run_points` reads which points are complete once, before any runs. `run_point` reads it again once it holds the point's lock: a point another session completed meanwhile ends `held`, with "completed in another session: skipped", and its library link is made as for a twin. `--rerun` still runs it (`record.stale`). A twin of this run whose entry is complete comes from the library, under `--rerun` too.
- **`--here` beside a live submission** (round 45 P2.1, K7). On a login node, a `heimdall run --here` whose stages hold `points` makes the check a second `heimdall cluster` makes, in configuration, before anything is written: when the Run's latest submission still has jobs pending or running, or `squeue` is missing or failing, it is refused, since the jobs' locks and this node's do not meet. `run --force` runs it anyway, and goes only with `--here` on a login node; elsewhere it is refused. A look (`--plan`, `--why`, `--show-config`) is not checked. The check is `cluster.live_submission`, which `cluster.refusals` calls too.
- **`run --stages` on a login node** goes to Slurm when its list holds `points` (and is refused there, as `cluster` takes no `--stages`, with `--here` as the hint); before, the test looked for a stage named `run`, which no list holds, so `--stages points` ran on the login node.
- **The prepare wait hears a stop** (round 45 P2.2, K2). A point waiting for a prepare cache entry another point or process fills polls both locks (this process's and the entry's `flock`) every `PREPARE_POLL` (1 s). A stop (Ctrl-C, or the point shed by `--jobs … --force`) ends the wait: the point ends stopped, the entry untouched. A pause waits on, since the point is running and a pause lets running points end.
