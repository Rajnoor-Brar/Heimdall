---
id: slurm
summary: a configuration on Slurm: run --with slurm, [slurm], the overseer's job and its foremen, sizes and the mix, time limits, a lost or waiting job, stopping, logs, the sync to a client
code: framework/core/execution/slurm.py, framework/core/execution/submitter.py, framework/core/execution/overseer.py, framework/core/execution/sizing.py, framework/core/offices/probe.py, framework/utilities/fetched/fetched.py
---

# On a Slurm cluster

`heimdall run <A>/<E> <configuration> --with slurm` runs a configuration on a cluster. It is planned and accepted on the login node, which then submits one small job, the **overseer**. The overseer submits the **foremen**, jobs whose workers run the points, and hands them work until none is left. A complete point is skipped, and the events are the same as anywhere. Run it on the login node, with Heimdall and the work dir on a filesystem the nodes see. Every key: [cluster settings](../../reference/settings/cluster.md). Setting a cluster up: [cluster](../setup/cluster.md).

**On this page:** [The jobs](#the-jobs) · [Time limits](#time-limits) · [When a job waits or is lost](#when-a-job-waits-or-is-lost) · [Following it](#following-it) · [Sent to a client](#sent-to-a-client)

**Which way a run goes:** `--with direct|slurm`; else `[run] with` (a work dir's `heimdall.toml` over `machine.toml`'s); else Slurm on a login node (a machine whose `machine.toml` has `[slurm]`), direct elsewhere. Where Slurm was not typed, a line says so.

```toml
[slurm]                       # machine.toml or heimdall.toml: this machine's defaults
account    = "my-group"
partitions = { day = "1-00:00:00", week = "7-00:00:00" }   # a job goes to the shortest holding its time
setup      = ["module load gcc/13"]
```

```toml
[slurm]                       # the errand file: the study's
time     = "04:00:00"         # each foreman's limit: required in one of the two
memory   = "8G"
sizes    = [8, 4]             # foremen of 8 CPUs, then of 4
max_jobs = { 8 = 4 }          # at most four of 8 CPUs
stop_before = 600             # seconds before its limit a foreman leaves cleanly

[slurm.overseer]
time = "1-00:00:00"            # the overseer's own: it hands over to a job like it

[slurm.finish]
time = "00:30:00"            # statistics, pages and report, when they need a job of their own
```

```bash
heimdall run Demo/jets energy_pdf --with slurm --plan   # print the job scripts, the sbatch lines and the mix; writes nothing
heimdall run Demo/jets energy_pdf --with slurm          # submit
heimdall runs Demo/jets/01_energy_pdf                   # its state, once
heimdall runs -w Demo/jets/01_energy_pdf                # follow it
heimdall runs -s Demo/jets/01_energy_pdf                # stop it; -ss kills it, and scancels its jobs
```

## The jobs

- **A foreman** has as many workers as its CPUs hold of the costliest point or shard. Each takes a task at a time: a point, a shard, or a merge once the shards it needs are there.
- **The mix:** `sizes`, largest first: foremen of a size until its cap in `max_jobs`, `max_jobs` itself, or `cores` (the CPUs asked together) is reached, then the next size; never more workers than there is work for. Unset `sizes` is one size, `cpus` or the costliest shard's cores. `--plan` prints a line a size, `N × S CPUs …: stopped by …`.
- **`spread = true`:** one foreman a node, sized to the node's idle CPUs (`sinfo`, leaving out nodes that hold a job of yours), largest gaps first. The overseer's job keeps off your other jobs' nodes too.
- **The statistics, pages and report** run beside the overseer when they fit its job, else in a job of `[slurm.finish]`'s size; `[slurm.pre]` does the same for a chain's `{ before }`.
- **The partition:** `partition` given anywhere wins; else `partitions` sends each job to the shortest one holding its `time`. A time none holds is refused, naming the longest.
- **Refused before anything is submitted:** `threads = 0` (it would be the login node's core count, in every identity); a task needing more cores than every size; `[slurm] image` outside that image ([images](../setup/images.md)); a second launch of a Run that is live.
- A configuration's `slurm = { … }` is over the errand file's, and `-D slurm.time=…` over everything.

The scripts are in the Run's `run/` folder. `--plan` prints each, with the `sbatch` lines, and writes nothing. In a job, the cores a process may use are the fewer of `$SLURM_CPUS_PER_TASK` and its affinity.

## Time limits

- **A foreman's:** `stop_before` its limit it starts nothing it cannot finish. A task whose estimated time still fits runs on, any other goes back to the queue at no cost, and another foreman is submitted while work remains.
- **The overseer's:** `[slurm.overseer] stop_before` (`"5m"`) before its own, it submits a job like itself and leaves; the next takes the Run up where it was, and the foremen run on meanwhile. So a Run may last longer than any one job. `heimdall runs` says `waiting` until the new job starts. Its `time` is to be two minutes longer than its `stop_before` at least; `stop_before = "0"` for a Run sure to end in a few minutes.

## When a job waits or is lost

- **A foreman that waits** in Slurm's queue holds no work; what is ready goes to whichever asks. Past `retire_after` (`"30m"`) it is withdrawn while another works, and at once when Slurm says it can never start: that size is given up, and a smaller one takes the work.
- **A foreman lost** with its node: Slurm is asked, its tasks go back to the queue, and another replaces it, `replace` (3) times a size at most.
- **A task** lost so more than `[runs] requeues` (5) times fails, cause `requeues`.
- **The overseer lost:** Slurm requeues its job, and the next one goes on from the Run's folder. If it does not come back, the same `heimdall run` takes the Run up.

## Following it

`heimdall watch AER` (`heimdall -c watch AER` in [the console](app.md)) shows each foreman with its job, node, partition and time left, or Slurm's reason while it waits. `heimdall runs --jobs N AER` caps the foremen from now on. Stopping, pausing and logs are as on one machine ([watching](watching.md)); each job's own Slurm output is in the Run's `logs/<NNN>/staff/`.

## Sent to a client

`[slurm] sync = ["lab"]` sends the Run, once everything else has ended, to a client that machine.toml's `[clients.lab]` names (`ssh`, a Host of `~/.ssh/config` with the sync key; `inbox`, a folder under the root that key is locked to on the client; `site`, this site's name there).

The key is set up once, on the client: its `authorized_keys` line `restrict,from="<site>",command="rrsync -wo <root>" <key>` lets it write under that root and do nothing else.

A task of its own does it, in a job of `[slurm.sync_job]`'s size (1 CPU), whatever the verdict: the record without its logs and keys, the results and reports, into `<inbox>/<site>/<work name>/`, every link sent as what it names, then `sync.toml` with the site's Heimdall revision. If it fails, that is said and the Run's verdict stands.

On the client, `heimdall retrieve` reads the inbox ([sites](sites.md)).
