# 01 · Correctness: where a cluster run differs from the same run here

Each finding: severity · verdict · overlaps · score (tech-debt: (impact + risk) × (6 − effort)) · the check that closes it.

The ground rule `cluster.py`'s docstring states (`cluster.py:1-25`): a job is an ordinary `heimdall run <A>/<E>/<R> --as-configured`, and "a point run as a job equals the same point run by hand". Under `--as-configured`, `session_plan.py:67-71` plans each point again on the node and compares its identity with the one configuration recorded on the login node; a mismatch marks the point `changed` and it is **not run** (`CHANGED`, `session_plan.py:401`). So anything that makes the node's plan differ from the login node's silently costs the whole array. The emulated test (`tests/integration/test_cluster_emulated.py`) runs every job on the machine that planned it, so it cannot see any finding in this file.

## C1 · `threads = 0` is resolved from the machine that plans, and hashed · P2 · confirmed by reading · new · score 28 · closed P1.1

`config_chain.py:342` and `tools.py:133` resolve `threads = 0` to `os.cpu_count()` at plan time, and `threads` is in every identity (`identity.py:27`). The login node plans with its core count; the compute node re-plans with its own. Different hardware → every point `changed`, none run, the finish job draws nothing. Even on one node type, `os.cpu_count()` is the node's cores, not the allocation's (`--cpus-per-task`): a 128-core node given 4 CPUs runs 128 Pythia threads in a 4-CPU cgroup.

The same goes for the advice in `docs/stable/setup/cluster.md` (another batch system: `-D errand.threads=$SLURM_CPUS_PER_TASK`): the identity then depends on the allocation size.

**Closed when:** a test plans `threads = 0` with `os.cpu_count` patched to 8, then re-plans `--as-configured` with 16, and the point runs (or the submission is refused up front with a reason). Options in `00_Index.md` Q2.

## C2 · `[cluster] image` jobs hash other binaries than the login node planned with · P1 when used · confirmed by reading · overlaps I-86 · score 30

The job runs `/opt/heimdall/launch.sh heimdall run … --as-configured` inside the image (`cluster.py:125-131`), with `HEIMDALL_MACHINE=/opt/himinbjorg` (`heimdall.def`'s `%environment`). Each tool's identity holds `exe_sha256` (`tools_argv.py:34`); the image's `App_Pythia` and stack were built inside the image (`heimdall.def`'s `%post`), so their hashes are not the login node's. Every point is `changed`, none run. `test_jobs_run_in_an_image_when_the_work_dir_names_one` (`tests/runner/test_cluster.py:371`) checks the script's text only.

Also inside the image: `machine.toml`, `runs/` and the default library location resolve under the image's read-only `/opt/himinbjorg`, not the host's. Jobs write no registry entry (`runs.begin`, `runs.py:363`), so that part holds today, but anything else a job writes under Himinbjorg fails read-only.

I-86 is already decided ("planning runs in the image and writes a `submit.sh` the host runs"). Until it is built, `[cluster] image` is a trap: **refuse it** with I-86's name (one line in `refusals`), rather than let it submit an array that runs nothing.

**Closed when:** I-86 is built, or `heimdall cluster` with `[cluster] image` is refused until then; a test plans on "host" binaries and re-plans with others and sees the refusal.

## C3 · `--status` and `--cancel` find the submission by planning the errand file again · P2 · plausible · new · score 24 · closed P2

`cmd_cluster` (`cli.py:108-145`) loads and configures the errand file *as it is now* for `--status` and `--cancel` too, then `latest()` (`cluster.py:196`) looks under that plan's Run folder. With auto-serial, an errand edited since the submission (baseline parts changed) configures a new Run number, so:

- `--status` says "no submission", while jobs run;
- `--cancel` says "no submission to cancel" and cancels nothing, while jobs run;
- an errand that no longer loads (an import moved, a typo) can neither show nor cancel its own jobs.

The submission's own record holds everything needed: `records/<A>/<E>/<R>/cluster/<stamp>/jobs.toml` and the registry entry (`jobs`, `submission`).

**Closed when:** a test submits (emulated), edits the errand so its baseline changes, then `--status` and `--cancel` still reach the submitted jobs.

## C4 · A submission's row never ends with counts or a verdict · P3 · confirmed by reading · new · score 16

The entry gets `points` (the number submitted, `cluster.py:324`) but never `points_total` / `points_completed`, which `house_status.py:350-362` shows as `NULL/NULL`. Jobs never write to it (`runs.begin` and `runs.start` skip a cluster job, `runs.py:363, 430`), so the entry is `submitted` forever: `heimdall runs` turns it into `on Slurm` or `ended` through squeue (`house_status.py:134-141`), never `done` or `failed`. Without squeue on PATH it stays `submitted`, and `house_clean.GOING` (`house_clean.py:153`) counts it as still going.

**Closed when:** the finish job writes the submission's verdict and counts from the markers (it runs last, `afterany`); `heimdall runs` shows `done 40/40` or `failed 3 of 40`.

## C5 · A submission's double-run guard fails open · P3 · confirmed by reading · new · score 12 · closed P1.3

`refusals` (`cluster.py:237-249`) is the only guard against submitting the same points twice. It fails open when:
- `squeue` fails (`active`, `cluster.py:222`: any nonzero exit is read as "ended long ago"; a slurmctld timeout is also nonzero);
- the process dies between the first `sbatch` and `jobs.toml` (`cluster.py:323`): no record, no guard;
- `squeue` is not on PATH (`cluster.py:247`).

Two jobs writing one point's folder is the cost. `PointLock` (`record.py:392`) stops the second writer, but it is an `flock`, so only where locks cross nodes (C6). On a `localflock` mount, C5 is P2.

**Closed when:** `jobs.toml` (or the entry) is written before the first `sbatch` and updated per job; an `squeue` failure that is not "invalid job id" refuses with its message.

## C6 · Locks across nodes are unproven · P2 · plausible · overlaps I-87 · score 20 · closed P6.2: they cross between nodes on hpc, not with the login node (V516)

`flock` holds the library index (`library.py:200, 212`), the queue (`runs.py:673`), a Run's drawing (`stages.py:358`) and the JSONL appends (`fileio.py:48`). On Lustre mounted `localflock`, or old NFS, these lock one node only. `cli.py:100` says so once when a configuration pools. Nothing probes it.

**Closed when:** the probe of `03_additions.md` A1 runs on the real cluster and two nodes contend for one lock.
