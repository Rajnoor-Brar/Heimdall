---
id: live-concurrency
summary: concurrent sessions and cores: a point re-checked under its lock, --here beside a live submission, the prepare wait, usable cores, core_weight, the bus's writers
affects: scale, run-queue, cluster, run-flow, live-runs
code: framework/runner/execute.py, framework/runner/site.py, framework/runner/events.py
issue: none
---

# Concurrency and cores (live)

## Now holds

- **A point is read again under its lock** (round 45 P1.1, the concurrency audit's K1). `run_points` reads which points are complete once, before any runs. `run_point` reads it again once it holds the point's lock: a point another session completed meanwhile ends `held`, with "completed in another session: skipped", and its library link is made as for a twin. `--rerun` still runs it (`record.stale`). A twin of this run whose entry is complete comes from the library, under `--rerun` too.
- **`--here` beside a live submission** (round 45 P2.1, K7). On a login node, a `heimdall run --here` whose stages hold `points` makes the check a second `heimdall cluster` makes, in configuration, before anything is written: when the Run's latest submission still has jobs pending or running, or `squeue` is missing or failing, it is refused, since the jobs' locks and this node's do not meet. `run --force` runs it anyway, and goes only with `--here` on a login node; elsewhere it is refused. A look (`--plan`, `--why`, `--show-config`) is not checked. The check is `cluster.live_submission`, which `cluster.refusals` calls too.
- **`run --stages` on a login node** goes to Slurm when its list holds `points` (and is refused there, as `cluster` takes no `--stages`, with `--here` as the hint); before, the test looked for a stage named `run`, which no list holds, so `--stages points` ran on the login node.
- **The prepare wait hears a stop** (round 45 P2.2, K2). A point waiting for a prepare cache entry another point or process fills polls both locks (this process's and the entry's `flock`) every `PREPARE_POLL` (1 s). A stop (Ctrl-C, or the point shed by `--jobs … --force`) ends the wait: the point ends stopped, the entry untouched. A pause waits on, since the point is running and a pause lets running points end.
- **Usable cores** (round 45 P3.1, K3). `paths.usable_cores()` is the cores this process may run on (`os.sched_getaffinity`, so `taskset` narrows it), else `os.cpu_count()`. `parallelism = "auto"`, `--plan`'s note and warning, `heimdall runs --jobs`' note and `utils build`'s `-j` (on a login node, at most `login_cores`) count it. `threads = 0` stays the machine's `os.cpu_count()`, as it is in each identity; `--plan` says "threads = 0 is this machine's N cores; this process may use M (taskset)" when they differ.
- **`core_weight` and the ceiling rule** (round 45 P3.2–P3.3). `[tool] core_weight` in a tool folder's `tool.toml`, and `core_weight` on a `[tools.<name>]` table, which wins: a float ≥ 0, the share of its per-instance cores a tool keeps busy. Shipped: Rivet 0.5, `yd2rt` 0.25, `merge` 0.25; every other folder 1. It sizes scheduling only and is in no identity, no seed and no serial's baseline. A point's busiest group needs Σ over its tables of ⌈P × instances × per-instance cores × weight⌉ at P points at once, a sharded table's copies being its instances. Pythia (threads 1) and Rivet at P = 2 need 2 + ⌈1⌉ = 3 cores, not 4; Rivet `shards = 4` beside Pythia needs 1 + ⌈4 × 0.5⌉ = 3. `"auto"` is the largest P whose need, by the costliest point, fits the usable cores (6 usable: P = 4). `--plan` prints a `cores:` line naming each table's terms when more than one point runs at once; a cluster job's CPUs line names them too (`rivet ⌈1 × 1 × 1 (one) × 0.5⌉ = 1`); the registry's `point_cores` is the need at one point.
- **The bus's writers** (round 45 P4.1, K4). The Journal (`--journal`), the run log (`run.jsonl`) and the run registry's Recorder hear the bus through an `events.Writer`: each event is queued at once, and a thread of its own (`heimdall-writer-…`) hands them on in order, so a slow disk never holds the bus's lock, and with it a tool's output reader. What they write may lag the events by the queue. A run's end closes each writer, which drains it, before the run log compacts, the registry's entry is finished, or `heimdall plot`'s job ends. What is emitted after a writer closed is dropped. A failing write is said once on stderr, and the writer goes on.

## No longer holds

- `parallelism = "auto"` as `os.cpu_count() //` the costliest point's cores; the cores a table keeps busy as its whole per-instance count.

## Decisions

- **V562** Round 45's scope (G1, the developer's, 2026-12-05): the concurrency audit's K1, K7, K2, K3, K4 and `core_weight`. K5, a host in temporary names, is not built: it matters only when two hosts write one Run, and K7's guard closes the main way that happens.
- **V563** `threads = 0` stays the machine's `os.cpu_count()` (G2), so no identity depends on `taskset`; whatever counts cores to use counts `paths.usable_cores()`, and `--plan` says when the two differ. The count is in `paths` (rank 0), which every counter may import; `draw/pool.py` keeps its own, as the draw package imports no `paths`.
- **V564** `core_weight` and the ceiling rule (G3 and the developer's "ceiling instead of floor"): a tool folder's `[tool] core_weight`, a table's over it, default 1; shipped Rivet 0.5, `yd2rt` 0.25, `merge` 0.25. A table's cores are ⌈P × instances × per-instance cores × weight⌉, summed; `"auto"` is the largest P whose need fits, not the usable cores ÷ a point's. Scheduling only: in no identity, seed or serial baseline. Gave up: a floor, which counts a lone Rivet as no core.
- **V565** `run --force` goes only with `--here` on a login node, and is refused elsewhere naming that. The live-submission check is made in configuration, beside the other refusals, and a look is not checked. `run --stages <list>` on a login node goes to Slurm when its list holds `points`.
- **V566** A stop ends a point's wait for a prepare entry; a pause does not, since the point is running and a pause lets running points end.
- **V567** The Journal, the run log and the Recorder write through `events.Writer`, a queue and a thread each: what they hold may lag the events by the queue, and each is drained before what reads it at the job's end.

## Stable pages need

- `scale`: "Keep `threads + shards` within the machine's cores" becomes the weighted rule, with the Pythia + Rivet example; `"auto"` as V564.
- `run-flow`: `execute.run_points`' `"auto"` (V564); `run_point` reads completeness again under its lock (K1); the prepare wait (V566).
- `run-queue` and `live-runs`: the writers (V567); `runs --jobs`' note counts the usable cores.
- `cluster`: `run --here --force` (V565); a cluster job's CPUs line names each table's terms.
