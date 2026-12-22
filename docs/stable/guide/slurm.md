---
id: slurm
summary: a configuration on Slurm: run --with slurm, [slurm], the pre job, workers and the finish job, the mix, partitions, a submission in heimdall runs, its logs, the sync to a client
code: framework/core/execution/sizing.py, framework/core/execution/slurm.py, framework/core/watcher/view.py, framework/core/ui/screens/watch.py, framework/core/offices/probe.py, framework/utilities/fetched/fetched.py, framework/core/offices/site.py, framework/core/cli/commands.py
---

# On a Slurm cluster

`heimdall run <A>/<E> <configuration> --with slurm` submits a configuration as Slurm jobs: a pre job, workers that run its points, and a finish job (merges left, post tools, plots and statistics). The submission is configured and accepted on the login node, and each job is an ordinary `heimdall run` of that Run as configured (`--as-configured`), so it skips a complete point and gives the same events. Run it on the login node, with Heimdall and the work dir on a filesystem the nodes see. Every key: [cluster settings](../../reference/settings/cluster.md). Setting a cluster up: [cluster](../setup/cluster.md).

**On this page:** [Workers](#workers) · [A submission](#a-submission) · [Sent to a client](#sent-to-a-client)

**Which way a run goes:** `--with direct|slurm`; else `--here` runs it on this machine; else `[run] with` (a work dir's `heimdall.toml` over `machine.toml`'s); else Slurm on a login node (a machine whose `machine.toml` has `[slurm]`), direct elsewhere. A look (`--plan`) and a later stage alone stay here unless `--with slurm` was typed; `--why` and `--show-config` always do. With Slurm, a run-only option (`--detach`, `--queue`, `--journal`, `--stages`, …) is refused, naming what sent it there. The old spelling `heimdall cluster` is refused, naming `heimdall run … --with slurm`; `[cluster]` is refused, naming `[slurm]`.

```toml
[slurm]                       # machine.toml or heimdall.toml: this machine's defaults
account    = "my-group"
partitions = { day = "1-00:00:00", week = "7-00:00:00" }   # a job goes to the shortest holding its time
setup      = ["module load gcc/13"]
```

```toml
[slurm]                       # the errand file: the study's
time     = "04:00:00"         # each worker's limit: required in one of the two
memory   = "8G"
sizes    = [8, 4]             # workers of 8 CPUs, then of 4
max_jobs = { 8 = 4 }          # at most four 8-CPU workers
stop_before = 600             # seconds: the run's pause, so a worker ends cleanly

[slurm.finish]
time = "00:30:00"
```

```bash
heimdall run Demo/jets energy_pdf --with slurm --plan   # print the job scripts, the sbatch lines and the mix; writes nothing
heimdall run Demo/jets energy_pdf --with slurm          # submit
heimdall runs Demo/jets/01_energy_pdf                         # its points, jobs, workers and progress
heimdall runs -w Demo/jets/01_energy_pdf                      # follow its jobs, from their state
heimdall runs -s Demo/jets/01_energy_pdf                      # stop it cleanly; a second -s (or --force) scancels
```

## Workers

- **A worker** is `heimdall run <A>/<E>/<R> --as-configured --stages points` with no point named: it runs as many shards at once as fit its CPUs, takes the shards to run in turn, and passes over one another worker holds (its lock). Whoever ends a point's last shard (with spares, its N-th complete) merges it; the finish job merges what a worker left. A worker stops a spare of a merged point when it next reads the point's marker, and runs none; the progress counts the shards merged, `20/20 shards (+5 spare)`. Workers start after the pre job, and the finish job after every worker.
- **The mix:** `sizes`, largest first, workers of a size until its cap in `max_jobs`, `max_jobs` itself, or `cores` (the CPUs asked together) is reached, then the next size; never more slots than shards to run. Unset `sizes` is one size, `cpus` or the costliest shard's cores. `--plan` and a submission print a line a size, `N × S CPUs (k shard(s) at once each): stopped by …`, and say how each job's CPUs were reached.
- **`spread = true`:** one worker a node, sized to the node's idle CPUs (`sinfo`, leaving out nodes that hold a job of yours), largest gaps first.
- **`stop_before`:** Slurm signals the worker that many seconds before its time; the run pauses, starts no more shards, and exits once its running ones end.
- **The partition:** `partition` given anywhere wins; else `partitions` sends each job (a worker, the pre, finish and sync jobs, the probe, a stack build) to the shortest one holding its `time`. A time none holds is refused, naming the longest.
- **Refused at `--plan` as at a submission:** `threads = 0` (it would be the login node's core count, in every identity), `[slurm] image` on a native plan (plan inside the image instead: [images](../setup/images.md)), a second submission while the first still has jobs pending or running (`--force` submits without checking, said and recorded), and a run with `--here` on a login node beside a live submission (`--here --force` runs it anyway).
- A configuration's `slurm = { … }` is over the errand file's, and `-D slurm.time=…` over everything.

## A submission

A submission is a launch ([run-tree](../internals/run-tree.md)): its scripts, logs, `launch.json` (the units it runs and their events, the jobs it expects, the asks) and `jobs.toml` (Slurm's own: the job ids, its state) are in `records/<A>/<E>/<R>/launches/<stamp>/`, written before the first `sbatch`; an older Heimdall's `cluster/<stamp>/` is read as it is.

Each script's last line is the `heimdall run` it makes, which can be typed by hand. A script writes `$HIMINBJORG`, the loader it sources and each root variable (`HEIMDALL_RECORDS`, …) resolved, as it writes the work dir: a node that mounts only the real path (no `/home/<user>` link to `/users/home/<user>`) finds them.

In a job, the cores a process may use are the fewer of `$SLURM_CPUS_PER_TASK` and its affinity, so a `taskset` inside the job is heard.

- **In `heimdall runs`:** one entry, `on Slurm · 0/4 (23/64 shards)`, its counts from the points' markers. `heimdall runs <A>/<E>/<R>` (or its job) prints each point, each job and worker task with its log when it failed, then `progress: 0/4 points · 23/64 shards · 3.10M/40.0M events · 85/s · ETA 09:12:00`, and a line a running unit. The finish job ends the entry: `done`, or `failed: k of n points complete`.
- **Following it:** `heimdall runs -w` reads its jobs' `state.json`s: on a terminal a frame (the run's line with Slurm's word, a line a job, the running points slowest first, the ended by verdict with each failure's reason), piped what changed and the run's line a minute; a job lost, failed or never heard is named with its host and its log's last line. It leaves when the finish job has ended the entry; Ctrl-C leaves the jobs running. `heimdall runs -w <A>/<E>/<R>/<point>` follows one running point and its tools' logs.
- **Stopping it:** `heimdall runs -s` asks every job to stop: each ends its running points cleanly within a heartbeat (10 s), partial outputs kept, and a job not yet started begins nothing. A second `-s`, or `--force`, `scancel`s at once ([run-control](../internals/run-control.md)).
- **Its logs:** each job keeps its account in `<submission>/jobs/<id>/events.jsonl` (a worker's id `<label>-<job>_<task>`), beside its Slurm log in `logs/`. `heimdall log <A>/<E>/<R>` prints the latest launch's jobs' accounts in the order they began; `heimdall log <A>/<E>/<R>/launches/<job>` (or `/cluster/…`) prints one job's Slurm log, and without a job lists them.
- **A dry run** (`--plan`) writes nothing: no `launches/<stamp>/` folder, no Run, no script. It prints each script, headed `── <job>.sbatch (not written) ──`, then the sbatch lines and `dry run: nothing written, nothing submitted`; the folder a submission would make is said `(not made)`. A `.dry` Run an older dry run left is taken back by the next real run.

## Sent to a client

`[slurm] sync = ["lab"]` sends the Run, once the finish job has ended, to a client that machine.toml's `[clients.lab]` names (`ssh`, a Host of `~/.ssh/config` with the sync key; `inbox`, a folder under the root that key is locked to on the client; `site`, this site's name there).

The key is set up once, on the client: its `authorized_keys` line `restrict,from="<site>",command="rrsync -wo <root>" <key>` lets it write under that root and do nothing else.

A sync job (`[slurm.sync_job]`, 1 CPU) runs `heimdall runs --sync <A>/<E>/<R>`: the record without its logs, the results and reports, into `<inbox>/<site>/<work name>/`, every link sent as what it names, then `sync.toml` with the site's Heimdall revision. Three tries, 1, 4 and 16 minutes apart. The outcome goes into `jobs.toml`; `heimdall runs <A>/<E>/<R>` prints `synced to lab: …`.

Typed by hand, the same command sends it again. On the client, `heimdall retrieve` reads the inbox ([sites](sites.md)).
