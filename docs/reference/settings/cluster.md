---
id: settings-cluster
summary: every key of [slurm], for running a job on Slurm
code: framework/schemas/run.toml
generated: true
---

Generated from the code; change it there. `heimdall explain <key>` says the same.

# `[slurm]`

[`time`](#time) · [`partition`](#partition) · [`partitions`](#partitions) · [`account`](#account) · [`qos`](#qos) · [`constraint`](#constraint) · [`gres`](#gres) · [`memory`](#memory) · [`cpus`](#cpus) · [`max_running`](#max_running) · [`cores`](#cores) · [`sizes`](#sizes) · [`max_jobs`](#max_jobs) · [`stop_before`](#stop_before) · [`spread`](#spread) · [`task_order`](#task_order) · [`mail`](#mail) · [`setup`](#setup) · [`image`](#image) · [`sbatch`](#sbatch) · [`pre`](#pre) · [`finish`](#finish) · [`sync`](#sync) · [`sync_job`](#sync_job) · [`build`](#build) · [`login_cores`](#login_cores) · [`port`](#port) · [`advertise`](#advertise) · [`replace`](#replace) · [`retire_after`](#retire_after)

## `time`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

Each job's wall-time limit, as `sbatch --time` takes it (`"02:00:00"`, `"1-00:00:00"`): one point's, for the points; **required** in one of the layers, because a site's default limit is a surprise `TIMEOUT`

## `partition`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`sbatch --partition`; unset: the one `partitions` chooses by `time`, else the site's default. Given in any layer, it wins: the user's choice over the site's table.

## `partitions`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Set once in a site's machine.toml: with no `partition` in any layer, each job (a worker, the pre, finish and sync jobs, the probe, a stack build) goes to the partition whose limit is the shortest that holds its `time`, the first listed of equal ones, and spread reads that partition's nodes. A limit is a Slurm time or `"UNLIMITED"`. A time no partition holds is refused, naming the longest.

## `account`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`sbatch --account`; unset: the user's default.

## `qos`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`sbatch --qos`

## `constraint`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`sbatch --constraint`, the nodes' features (`"avx2"`)

## `gres`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`sbatch --gres` (`"gpu:1"`)

## `memory`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`sbatch --mem` per job (`"8G"`); unset: the partition's default.

## `cpus`

| Type | Default | Acceptable |
|---|---|---|
| integer | `0` | at least 0 |

`sbatch --cpus-per-task`; `0`: the costliest point's cores, as `--plan` counts them (its generator's `threads`, a tool's copies, an integrated program's threads and one more)

## `max_running`

| Type | Default | Acceptable |
|---|---|---|
| integer | `0` | at least 0 |

Once the points array's throttle (`--array=1-N%K`), when a job was a point; now read as `max_jobs` when that is unset (design 19 P2). `parallelism` is not used: a worker runs as many shards at once as its CPUs fit.

## `cores`

| Type | Default | Acceptable |
|---|---|---|
| integer | `0` | at least 0 |

The workers' mix by the cap (design 19 D4): workers of `sizes`' first size until its `max_jobs`, `max_jobs` or `cores` is reached, then the next size; never more slots than shards to run. `0`: `max_jobs` and the shards alone cap it.

## `sizes`

| Type | Default | Acceptable |
|---|---|---|
| list of integers | — | — |

Each worker is `heimdall run <A>/<E>/<R> --as-configured` on its CPUs, its shards as many at once as fit them (`$SLURM_CPUS_PER_TASK`); `[c]` is one size, the array of before (D13). A size below a shard's cores is said at `--plan`: it runs on fewer CPUs than its threads, with the same identity.

## `max_jobs`

| Type | Default | Acceptable |
|---|---|---|
| integer or table | `0` | — |

A site's limit of running jobs a user (`hpc`: 50), or a table of a cap a size: `{ 8 = 4, 2 = 16 }`. `0`: none; `max_running`, the array's throttle before, is read as it when this is unset.

## `stop_before`

| Type | Default | Acceptable |
|---|---|---|
| string | `""` | — |

`--signal=B:USR1@<seconds>` (design 19 D18): a worker paused this long before its limit starts no shard more and ends once its running ones end; the finish job merges and runs what is left unmerged, and `run --with slurm` again runs what is incomplete. Empty: no signal.

## `spread`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

At submission, `sinfo -N` on the partition gives each node's free CPUs; the nodes holding a job of ours are left out, and one worker a node is sent with `--nodelist` and `--cpus-per-task` its gap, capped at `sizes`' first, largest first, until `cores`; a gap below `sizes`' last is left. A snapshot: a gap taken meanwhile leaves its worker pending. For a site that cleans a user's jobs on a node together (`param`)

## `task_order`

| Type | Default | Acceptable |
|---|---|---|
| string | `"prepare_balanced"` | `"sequential"`, `"point_balanced"`, `"prepare_balanced"` |

`sequential`: the point with most shards done, so points complete one after another. `point_balanced`: the point with the fewest shards done, then the fewest running, so every point goes on together and most complete near the end; a failed shard is not done. `prepare_balanced`: the prepares (Sherpa, Herwig, MadGraph, Whizard) more than one shard or point waits for, so as many as can prepare at once, then as `sequential`; in a Run with none to make it is `sequential`. A merge goes first and a waiting spare last under each. Never part of an identity.

## `mail`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`sbatch --mail-user`, with `--mail-type=END,FAIL`

## `setup`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | `[]` | — |

Shell lines each job runs first, before it sources Heimdall's `gjallarhorn.sh` (`"module load gcc/13"`): what the nodes need that the login shell had.

## `image`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

A launch made inside an image, through its shim, runs its jobs in that image, with or without this key. With it, a launch made anywhere else is refused: its points' identities would be of other binaries than its jobs run. `setup` still runs first, on the node (`"module load apptainer"`). `heimdall image build` makes an image.

## `sbatch`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | `[]` | — |

Any other `sbatch` options, each as written (`"--exclusive"`, `"--export=NONE"`, `"--reservation=r"`), after the ones the keys above give.

## `pre`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The resource keys (`time`, `partition`, `account`, `qos`, `constraint`, `gres`, `memory`, `cpus`, `sbatch`) for the pre job only, over the others.

## `finish`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The resource keys for the finish job only (the combined groups, the post tools and the plots), over the others; its `cpus` default to 1.

## `sync`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | `[]` | — |

Design 19 P5: with clients named, a sync job follows the finish job (`afterany`) and rsyncs the Run (records without `logs/`, results, reports) into each client's `<inbox>/<site>/<work name>/`, then `sync.toml` last; `heimdall runs --sync <A>/<E>/<R>` sends again by hand. A client machine.toml does not name is refused when the submission is planned; a failed sync never changes the Run's verdict. Empty: nothing is sent.

## `sync_job`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The resource keys for the sync job only, over the others; its `cpus` are 1 and its `time` 30 minutes unless this table says (the sync job's own `sync`, design 19 P5's `[slurm.sync]`, is this table, as `sync` names the clients)

## `build`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The resource keys for a stack build that `heimdall stack build` or `bifrost -b`/`-c` submits from a login node, over machine.toml's `[slurm]`; its `cpus` default to 8, and its `time` (or `[slurm]`'s) is required.

## `login_cores`

| Type | Default | Acceptable |
|---|---|---|
| integer | `4` | at least 1 |

On a login node (machine.toml has `[slurm]`), the cores a command takes when it would otherwise take every one: `heimdall build`'s `make -j` unless `-j` is given.

## `port`

| Type | Default | Acceptable |
|---|---|---|
| integer | `0` | at least 0 |

The overseer binds `tcp://*:<port>` for its desk and `<port + 1>` for its beats, as a CurveZMQ server admitting only the Run's client key (design 31 · 01 § The wire); `0`: two ephemeral ports, which `live/endpoint` names.

## `advertise`

| Type | Default | Acceptable |
|---|---|---|
| string | `""` | — |

The address live/endpoint names: an address or an interface name; empty: this host's name resolved.

## `replace`

| Type | Default | Acceptable |
|---|---|---|
| integer | `3` | at least 0 |

A foreman job lost while work remains is replaced at most this often a size, then a Failure.

## `retire_after`

| Type | Default | Acceptable |
|---|---|---|
| integer or string | `"30m"` | — |

Its place in the queue is all it holds: work goes to whichever foreman asks. Its size is not submitted again while a foreman is up; a smaller `sizes` entry may take its place. A Run with no foreman up waits for its pending jobs.
