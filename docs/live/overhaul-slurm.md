---
id: live-overhaul-slurm
summary: a launch on Slurm: the job scripts, what the overseer submits, CurveZMQ over TCP, a lost foreman, walltime, sync, a site and an image
affects: runner, slurm, example-slurm, cluster, sites, images, example-image, updates, verify
---

# On Slurm and on a site

What a launch does on Slurm. The rest of Heimdall 3: [overhaul](overhaul.md). The tests emulate Slurm's commands on one PC (`tests/fake_slurm.py`: `sbatch`, `squeue`, `sacct`, `scancel` with `--signal`, `scontrol requeue`). The drills (round 64 P7d1) are `tests/drills/run.sh <site>|emulated [drill …]`: stop and continue a foreman past its lease, `scancel` one, requeue the overseer's job, a point's two shards at once, a watcher killed and started again, a second overseer job held by `singleton`. Each is a Run of `Demo/jets single` of its own serial, and adds a line to `forge/drills/report.md`. Each passes on the emulated Slurm (`tests/integration/test_drills_emulated.py`, slow). All but `late`, which is the emulation's alone, passed on `hpc` (Slurm 23.11, Linux 4.18) on 2026-12-22. Inside an image on `param` (Slurm 20.11, Linux 3.10), `scancel` and `requeue` passed the same day; `shards` got one foreman there, so its overlap is not shown. On a site that cleans a user's jobs on a node together, `--spread` runs them in turn, a foreman a node.

**Now holds:**
- `framework/bin/heimdall run <config> [configuration] --with slurm` makes a Slurm launch. `time` is required in the merged `[slurm]`. `[slurm] image` is refused unless the launch is made inside that image (§ Images). A task needing more cores than every `[slurm] sizes` entry is refused at planning, naming the task, its cores and the sizes.
- `core.execution.slurm` writes the launch's scripts into the Run's `run/` folder, whole at each launch. Its sizing rules are [slurm](../stable/guide/slurm.md)'s (`settings`, `job_settings`, `directives`, `max_jobs`, `mix`, `spread`, `seconds`). The scripts are:
  - `overseer.sbatch`: `--job-name=heimdall-<run uuid8>`, `--dependency=singleton` and `--requeue`, with `[slurm.overseer]` over `[slurm]`;
  - `foreman.<size>.sbatch`: one per `[slurm] sizes` entry, running `staff foreman <AER> --job $SLURM_JOB_ID --cores <size> --slots <its workers>`, plus `--signal=B:USR1@<stop_before>` when `stop_before` is set;
  - `stage.<stage>.sbatch`: sized by `[slurm.pre]` or `[slurm.finish]`.
  `run/slurm.json` holds the merged `[slurm]` the overseer reads.
- Step 7 `sbatch`es the overseer's script and appends `{"kind": "submitted", "overseer": {"job": …}}` to `attempts.jsonl`. A failed `sbatch` appends an `end` line `failed` with the failure `slurm.submit` and Slurm's words.
- The overseer submits through a `Submitter` (`core.execution.submitter`), from its turn. `sbatch` and `sacct` run in a thread, and their answers are read in the next turn.
  - Foremen are submitted once `pre` is done, as many as `mix` gives for the work left, capped by `max_jobs`.
  - With `[slurm] spread`, one foreman goes to each node `sinfo` shows idle, with `--nodelist`. Its size is the largest `sizes` entry the node's gap holds. The overseer's job is submitted with `--exclude` of the nodes that hold a job of yours: a site that cleans a user's jobs on a node together (`param`) kills it with the first that ends. A job of yours that comes to its node later, from outside Heimdall, still can.
  - A stage foreman is submitted for a run-level task that does not fit `f00`.
  - Each job is a `staff` row, `submitted` with its job id. A foreman says `--who fNN`, given as its script's argument.
  - A failed `sbatch` is tried again after 1, 4 and 16 minutes; one refused because the job can never start as asked (too many CPUs, too long, no such partition) is not. Then it is a Failure `slurm.submit`, and no more foremen of that size are submitted. The staff row keeps the submission message separately from its path and hint, so a long record path cannot displace Slurm's reason.
- The overseer binds `tcp://*:<[slurm] port>` and the port after it, or ephemeral ports, as a CurveZMQ server with the Run's `run/keys/`. ZAP (`core.execution.keys.Gate`) admits only the Run's client key, and a refused peer is a Warning `wire.refused` that names its address. `live/endpoint` names `[slurm] advertise` (an address, or an interface read through `ip -j addr`), else the address the host's name resolves to. No key's text is logged or written to `.state` or the endpoint. A direct launch binds no TCP port.
- **A lost foreman:**
  - A suspect task held by a Slurm foreman goes back to `ready` only when `sacct` says that foreman's job has ended. `sacct` is asked at most once a minute per job.
  - A job Slurm says is running but that has been unheard past `lost_after` is `scancel`led first.
  - The foreman's row becomes `lost` with Slurm's state, in an Error `foreman.lost`.
  - A foreman lost while work remains is replaced, at most `[slurm] replace` (3) times per size. After that it is a Failure `slurm.replace`. Once every size is given up (lost past `replace`, or past its `sbatch` retries) and no foreman is left, the foremen's work still waiting fails, cause `slurm`, at no try, with a Failure `slurm.no_foremen`: the run ends `failed`, and a relaunch takes that work again.
  - A task requeued more than `[runs] requeues` (5) times fails with cause `requeues`.
- **A foreman that gets no node.** A pending job holds only its place in the queue: work goes to whichever foreman asks.
  - One `squeue` a minute asks about every job not heard from yet. `runs` and the app show it as `f03 pending 12 min (Priority)`, with Slurm's reason. A job that ended before it started is lost and replaced as above.
  - It is retired at once when the other foremen hold the work left (the one Slurm expects to start last goes first, else the newest; waiting spares are not counted), or when Slurm's reason is one waiting never clears (`CANNOT_START` in `core/execution/submitter.py`). The second is a Failure `slurm.cannot_start`: that size is given up, a smaller one takes the work, and `slurm.no_foremen` says why if none is left.
  - Pinned by `spread` to a node taken meanwhile, it is moved when `sinfo` shows another idle node; otherwise it waits.
  - Past `[slurm] retire_after` (`"30m"` since its submission; `0`: never) it is retired while another foreman is up. Its size is not submitted again until none is up. With no foreman up, pending jobs are left to wait.
  - Retiring is `scancel --state=PENDING`, so a job that starts at that moment is kept. Its row is `gone`, `retired: <why>`, once Slurm says the job ended, with a Notice `foreman.retired`. It costs no try and does not count against `replace`.
  - No foreman is submitted while those there hold the work left.
- **A stage's own job** that ends before its task is done is replaced at most `replace` times, then its task fails, with a Failure `slurm.no_stage`.
- **At the Run's end** every job not started is cancelled, one whose `sbatch` is still under way included.
- **Walltime:** a foreman acts on `SIGUSR1`, or when `SLURM_JOB_END_TIME` minus now is below `stop_before`. A running task whose estimated time fits what is left runs on. Any other running task is cancelled and requeued, which costs no try. The workers then drain, and the foreman ends 0, logging `foreman.walltime`. On `SIGTERM` (a `scancel`, a preemption, the time limit) every running task is requeued so, and it logs `foreman.told_to_go`: Slurm sends it to the batch script, which is the foreman, and leaves the workers. A foreman that leaves says so first (`Leaving`; its row is `draining`), so the overseer gives it nothing more and a task handed back spends one requeue. A task being committed is let finish. A `Bye`, a worker's or a foreman's, requeues what is still held there.
- `core.offices.probe` has three rows more: `curve` on each side, `sbatch --test-only` from the node, and a TCP connection from the node to the login side's listener.

- Sync is carried as a run-level task on a separate stage foreman, using `[slurm.sync_job]`. It waits for earlier stages to end even when they fail; its own failure is reported without changing the Run’s verdict. Never sent, by `sync`, `retrieve` or `unify` (`home.stays_home`): the Run's CURVE keys (`run/keys/`), `live/` but `work.db`, and `logs/` but `logs/attempts.jsonl` (`retrieve --logs` fetches the rest). `sync` sends that file with the final marker, with this attempt's `end` line, the points' verdict, `by = "sync"`: `runs`, `log`, `show`, `status` and `unify` read the copy as an ended Run. The overseer publishes `work.db` before it hands the sync out. Per-client outcomes live in `logs/<attempt>/sync.toml`.

- **On a site** ([sites](../stable/guide/sites.md)): `site init|send|do` and `retrieve` as that page says; `run --on` is refused. `heimdall site do <site> -- run <A>/<E> --with slurm` submits there, `site do <site> -- runs -w <AER>` follows it.
- **Images** and their shim are as [images](../stable/setup/images.md) says. A launch through the shim writes scripts that start the overseer and each foreman by the shim, so they run in the same image; the staff's `sbatch`, `sacct`, `squeue`, `scancel` and `sinfo` go to the host by the shim's relay, one at a time. An image made before Heimdall's packages were in the base takes them from `<Himinbjorg>/venv-image`: run `heimdall --raw bash /opt/heimdall/env/overhaul.sh` once, through the shim. Tried on an emulated Slurm with a stand-in for the image; not yet on a cluster.

**No longer holds:** a pre job, an array of workers and a finish job; `run --as-configured` as a job's command; `launches/<stamp>/`, `jobs.toml`, `forced`; `--here`, `--force` beside a live submission (a second launch of a live Run is refused); `runs --sync` by hand; `[slurm] image` from outside the image it names.

**Stable pages need:** `slurm` from § Workers on, `example-slurm` (submitting, following, stopping, the Runs' names), `cluster` § The submission's rules and the probe's three rows, `sites` (`--on`), `images`, `example-image` and `updates` where they submit from an image.
