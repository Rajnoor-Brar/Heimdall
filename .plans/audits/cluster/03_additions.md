# 03 · What to add, so the cluster feels like the lab PC

What a user does on the lab PC, and where the cluster leaves them today:

| On the lab PC | On the cluster today | Gap |
|---|---|---|
| `heimdall run X` | `heimdall cluster X` (and `time` set somewhere) | another verb: S1 |
| `heimdall runs` shows progress `12/40` | `NULL/NULL`, `on Slurm`, `ended` | C4 |
| `heimdall runs -w` watches | refused: "on Slurm's nodes" (`session_jobs.py:45`) | A4 |
| `heimdall runs -s` stops | points to `heimdall cluster … --cancel` | S1 |
| `heimdall log` | job logs in `records/…/cluster/<stamp>/logs/`, named by `--status` only when failed | A4 |
| `parallelism = 4` uses the machine | ignored; one point per array task (`cluster.py:227-234`) | A3 |
| a failure says what failed | `--status` per point, then the log path | fine |
| a rerun runs only what is incomplete | the same: a new `heimdall cluster X` submits incomplete points only | fine; say so in the guide |

## A1 · `heimdall cluster --probe`: the site checked before a study · P1 · score 32 · closed P5, P6.2, P6.4

The first real submission should not be a study. One tiny job (one node; a two-task array for the lock) that checks, from a compute node, what `docs/stable/setup/cluster.md` assumes, and prints one line each:

1. `$HEIMDALL`, `$HEIMDALL_MACHINE` and the work dir are seen at the same paths;
2. `gjallarhorn.sh` loads after `[cluster] setup`, with no error (the `set -eo pipefail` after it, `cluster.py:135`, kills the job on any);
3. each tool's executable runs (`App_Pythia --version`, `rivet --version`), and its `sha256` equals the login node's (C2);
4. `os.cpu_count()`, `sched_getaffinity`, `$SLURM_CPUS_PER_TASK` (C1);
5. `flock` contention between the two tasks on a file in `records/` (C6, I-87); `mkfifo` in the records folder;
6. the filesystem type of records/, Himinbjorg and `$TMPDIR` (`stat -f`), and free space.

It closes the "Proven so far: emulated only" line of the setup page, and is what I-87 asks for, made repeatable for the next site.

## A2 · Slurm-aware cores, outside identities · P2 · score 24

`execute.auto_parallelism` (`execute.py:205-209`), the oversubscription notes (`session_plan.py:225-235`, `cli_runs.py:646`) and `threads = 0` all read `os.cpu_count()`. In a job, the allocation is `len(os.sched_getaffinity(0))` (the plot backend already uses it: `plot/mpl/backend.py:114`). One `paths.usable_cores()` for all of them. For `threads = 0` the identity question is Q2.

## A3 · Several points per array task · P2 · score 20 · superseded by A10

Today one point = one task = one `sbatch` array element, with Heimdall's start-up (sourcing the environment, ~0.3 s imports, a plan of the Run) each time. For a study of hundreds of short points, the scheduler's overhead and `MaxArraySize` (often 1001) bite first. `[cluster] per_task = K` (points per task, run with the configuration's `parallelism` inside the allocation, `cpus = parallelism × cores`) uses the code that already runs several points at once. `points.txt` gets K names a line; the job passes `--points a,b,c`.

## A4 · The submission in the usual views · P2 · score 20 · with S1

- `heimdall runs`: counts from the `.complete` markers of the submission's points (cheap: a glob), so a submission reads `on Slurm 12/40 (3 failed)`.
- `heimdall runs -w <id>`: a view that polls markers and `squeue` every N s; no sockets needed.
- `heimdall log <id>`: lists the submission's logs, a failed task's first.
- `heimdall runs -s <id>`: `scancel`.

## A5 · A login-node guard · P3 · score 15

A plain or detached `heimdall run` on a login node (`sbatch` on PATH, no `SLURM_JOB_ID`) is the usual way to get a study killed by the site's process limits, and to anger its admins. A note at configuration (`note: this looks like a Slurm login node: heimdall run --on slurm submits it; -D … to run here anyway`), once, not a refusal: small checks are fine to run there.

## A6 · Node-local scratch for a point's working files · P3 · plausible · score 12

A point's FIFOs and scratch files live in its folder under `records/` (`tools_point.py:140`), on the shared filesystem. A FIFO on Lustre or GPFS works if the mount allows it (A1 checks it), but the scratch files (HepMC, shards) are heavy I/O on a filesystem that charges for it. `$TMPDIR` (node-local on most sites) for the work folder, with the products moved into `records/` at the end. Only if A1 shows the shared filesystem refuses FIFOs or is slow: measure first.

## A7 · Where Himinbjorg goes on a cluster · P3 · docs · score 12

`~/Himinbjorg` is the default (`paths.py:405`). On most clusters `$HOME` is a small quota (10–50 GB) and sometimes not on compute nodes at full speed; `forge/downloads/` alone is 3.3 GB. The setup page should say: `export HEIMDALL_MACHINE=/project/<group>/<you>/Himinbjorg` before the build, and `build_stack.py` could warn when the target's free space (`paths.check_free` exists) is under what the toolkit needs.

## A8 · The finish job tells you · P4 · score 8

`[cluster] mail` exists (`cluster.py:104-105`). I-144's `notify = "command"` would fit the finish job: one line when a study ends, its counts (C4).

## A9 · The CPUs a job asks for, per tool · P2 · confirmed by reading · score 24 · closed P3.1–P3.2

The developer's word (2026-12-02): a larger request waits longer in the queue, and some tools' load is negligible. Today, with `[cluster] cpus` unset, a job asks for `execute.cores()` (`execute.py:183-202`): a generator counts its `threads`, a tool its own `cores`, **every other tool 1**. A tool's `cores` has `min = 1` (`schema/run.toml:656-659`), so nothing can be counted as negligible: Pythia (4 threads) → Rivet → two light helpers asks for 7. `[cluster] cpus = N` overrides the whole count, but it is edited by hand whenever `threads` changes.

The benchmark (05 F5) prices under-asking: threads beyond the allocation share its cores at the cost of their real load, so an idle helper costs almost nothing shared. Rivet is not idle: it is the limit of a Pythia → Rivet chain (doc:scale), and keeps its core. Which tools are negligible depends on the chain, so the setting is per tool.

**Wanted:** a tool's `cores = 0` (counted as nothing), `[cluster] cpus = N` kept as the override, and `--plan` (and `cluster --plan`) printing the request and how it was made: `cpus 4 = pythia threads 4 + rivet 0`. **Check first:** a tool's `cores` is in no identity (`tools_argv.py:32-34` suggests not); a test proves it before `cores = 0` is offered. **Limit:** one array asks one size, the largest point's; arrays split by size only if studies vary `threads`.

**Closed when:** a chain with a helper at `cores = 0` asks for the generator's threads plus Rivet's 1, `--plan` prints the sum, and no point's identity changed.

## A10 · Workers that pull points, in a mix of sizes the user sets · P1 · score 32 · supersedes A3

The developer's word (2026-12-02): the user says explicitly the **total cores**, the **most jobs of a given core count**, and/or the **preferred core counts** of the job requests; the site decides what is free, and it changes (on `hpc` that day: four free 8-core nodes, so 4×8 or 8×4, never more than 32 cores at once; 05).

**How it runs** (proven by reading, `execute.py:486-494`; measured on `hpc`, `~/cpu_test/test_pull/`): each worker is one `heimdall run <A>/<E>/<R> --as-configured --stages points` with `parallelism` = its CPUs ÷ a point's cores. A point another worker holds is skipped ("running in another session: skipped"), a complete one too; so workers that start first run most, a late one finds nothing and ends in seconds, and the first to find nothing cancels the workers still queued. The finish job runs `afterany` on every worker. It replaces the array: one array is one size, workers are any mix.

**Measured on `hpc` (2026-12-02; 40 points of 4 threads, about 44 s each; only four 8-core nodes free that day):** pull (4×8 + 8×4 workers) 243 s, the array (40 × 4) 250 s: a draw. Both reached 32 cores, and both gave the faster nodes 12 points and the slower 8 (an array task that ends sooner frees its slot sooner too). Pull used 4 jobs (8 more queued, cancelled when the points ran out) where the array used 40, each waiting 93 s on average. So pull's case is **the mix of sizes and the job count** (`hpc` runs 50 jobs a user), and Heimdall's start-up paid once a worker, not once a point; not speed against an array of one size. 2-core jobs reach gaps the larger never did: 32 × 2 held 36 cores at once, 8 × 4 + 16 × 2 held 38 (n38, n87, n118 joined), against 32 for every 8- and 4-core mix: +12 to +19 %, for many more jobs, and only for points of 2 cores or fewer. Largest first, then small, did best: 4×8 then 16×2, and 4×8 then 4×4 then 8×2, each held 40 cores at once (+25 %); `sizes = [8, 2]`, `max_jobs = { 8 = 4 }`, `cores = 64` is the first of them. So the preference order matters: largest first.

**The keys (a proposal, `[cluster]`, any layer; machine.toml holds a site's):**

```toml
cores    = 64                 # all workers' CPUs at once, at most
sizes    = [8, 4]             # the CPUs a worker asks, preferred first; default: one point's cores (A9)
max_jobs = { 8 = 4, 4 = 8 }   # at most this many workers of a size; default: as many as `cores` allows
```

The developer's rule (2026-12-02): "a list of preferred core counts like [8, 4]: once 8c jobs are maxed, move to 4c". So the mix: sizes in order, each taking `min(max_jobs[size], what cores has left ÷ size, the points still to run ÷ (size ÷ a point's cores))` workers. `--plan` prints it and how it was made: `workers 4×8 + 8×4 = 64 cores (cores 64; sizes 8, 4; max_jobs 8=4, 4=8); 2 and 1 points at a time`.

**Refused or said:** a size not a multiple of a point's cores (a worker of 4 for a `threads = 8` point runs it at half speed, measured; refused, naming A9's count); a mix past the site's limits when machine.toml states them (`hpc`: 300 CPUs and 50 running jobs a user, QOS `normal`; 05); `cores` below one point's.

**Needs:** a claim that holds across nodes: `PointLock`'s `flock` where A1 shows it holds (`param`'s Lustre is mounted `flock`), else an `O_EXCL` or `mkdir` claim (the test used `mkdir`). `--status` per worker, not per array task; C4's counts from the markers.

**"Maxed", read two ways (Q8b):** by the cap, at submission (`max_jobs[8]` reached, or `cores` used up; with no cap on 8, no 4 is made), or by the queue (8-core workers still pending, so 4-core ones are added while they wait: needs `sbatch --test-only` at submission, or a watcher on the login node). **Decided 2026-12-02: by the cap.** The queue's reading is an idea, on evidence.

**Closed when:** an emulated submission with `sizes = [8, 4]`, `max_jobs = {8 = 4, 4 = 8}` writes 12 workers, runs every point once, cancels the queued workers when the points run out, and `--plan` prints the mix with its making.
