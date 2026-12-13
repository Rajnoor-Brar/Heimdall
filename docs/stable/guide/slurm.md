---
id: slurm
summary: a configuration on Slurm: run --with slurm, [slurm], the pre job, workers and the finish job, the mix, partitions, a submission in heimdall runs, its logs, the sync to a client
code: framework/runner/cluster.py, framework/runner/cluster_watch.py, framework/runner/cluster_probe.py, framework/runner/site.py, framework/runner/cli.py
---

# On a Slurm cluster

`heimdall run <A>/<E> <configuration> --with slurm` submits a configuration as Slurm jobs: a pre job, workers that run its points, and a finish job (merges left, post tools, plots and statistics). The submission is configured and accepted on the login node, and each job is an ordinary `heimdall run` of that Run as configured (`--as-configured`), so it skips a complete point and gives the same events. Run it on the login node, with Heimdall and the work dir on a filesystem the nodes see. Every key: [cluster settings](../../reference/settings/cluster.md). Setting a cluster up: [cluster](../setup/cluster.md).

**Which way a run goes:** `--with direct|slurm`; else `--here` runs it on this machine; else `[run] with` (a work dir's `heimdall.toml` over `machine.toml`'s); else Slurm on a login node (a machine whose `machine.toml` has `[slurm]`), direct elsewhere. A look (`--plan`) and a later stage alone stay here unless `--with slurm` was typed; `--why` and `--show-config` always do. With Slurm, a run-only option (`--detach`, `--queue`, `--journal`, `--stages`, …) is refused, naming what sent it there. The old spelling, `heimdall cluster`, is read as `heimdall run --with slurm` until 2027-01-01, and `[cluster]` as `[slurm]`.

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
heimdall runs -w Demo/jets/01_energy_pdf                      # follow its workers
heimdall runs -s Demo/jets/01_energy_pdf                      # scancel it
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

Scripts and logs are in `records/<A>/<E>/<R>/cluster/<stamp>/`; its `jobs.toml` is written before the first `sbatch` and holds the job ids, the units it runs and their events. Each script's last line is the `heimdall run` it makes, which can be typed by hand. A script writes `$HIMINBJORG`, the loader it sources and each root variable (`HEIMDALL_RECORDS`, …) resolved, as it writes the work dir: a node that mounts only the real path (no `/home/<user>` link to `/users/home/<user>`) finds them. In a job, the cores a process may use are the fewer of `$SLURM_CPUS_PER_TASK` and its affinity, so a `taskset` inside the job is heard.

- **In `heimdall runs`:** one entry, `on Slurm · 0/4 (23/64 shards)`, its counts from the points' markers. `heimdall runs <A>/<E>/<R>` (or its job) prints each point, each job and worker task with its log when it failed, then `progress: 0/4 points · 23/64 shards · 3.10M/40.0M events · 85/s · ETA 09:12:00`, and a line a running unit. The finish job ends the entry: `done`, or `failed: k of n points complete`.
- **Following it:** `heimdall runs -w` reads every worker's events into the usual view, with Slurm's word for its jobs and the progress each minute; it leaves when the finish job has ended the entry. Ctrl-C leaves the jobs running.
- **Its logs:** each worker keeps its events in `<submission>/events/<label>-<job>_<task>.jsonl`, beside its Slurm log; the Run's `run.jsonl` is the finish job's. `heimdall log <A>/<E>/<R>` prints the latest submission's workers' files, then `run.jsonl`; `heimdall log <A>/<E>/<R>/cluster/<job>` prints one job's Slurm log, and without a job lists them.
- **A dry run** (`--plan`) writes nothing: no `cluster/<stamp>/` folder, no Run, no script. It prints each script, headed `── <job>.sbatch (not written) ──`, then the sbatch lines and `dry run: nothing written, nothing submitted`; the folder a submission would make is said `(not made)`. A `.dry` Run an older dry run left is taken back by the next real run.

## Sent to a client

`[slurm] sync = ["lab"]` sends the Run, once the finish job has ended, to a client that machine.toml's `[clients.lab]` names (`ssh`, a Host of `~/.ssh/config` with the sync key; `inbox`, a folder under the root that key is locked to on the client; `site`, this site's name there). The key is set up once, on the client: its `authorized_keys` line `restrict,from="<site>",command="rrsync -wo <root>" <key>` lets it write under that root and do nothing else. A sync job (`[slurm.sync_job]`, 1 CPU) runs `heimdall runs --sync <A>/<E>/<R>`: the record without its logs, the results and reports, into `<inbox>/<site>/<work name>/`, every link sent as what it names, then `sync.toml` with the site's Heimdall revision. Three tries, 1, 4 and 16 minutes apart. The outcome goes into `jobs.toml`; `heimdall runs <A>/<E>/<R>` prints `synced to lab: …`. Typed by hand, the same command sends it again. On the client, `heimdall retrieve` reads the inbox ([sites](sites.md)).
