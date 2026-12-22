---
id: slurm-staff
summary: a Run's staff on Slurm: the job scripts, how the overseer submits and gives up foremen, the socket between nodes, time limits, the overseer's handover
code: framework/core/execution/slurm.py, framework/core/execution/submitter.py, framework/core/execution/keys.py, framework/core/execution/overseer.py
---

# The staff on Slurm

What a user sets and sees: [slurm](../guide/slurm.md). The staff anywhere: [live runs](live-runs.md). Why: [decisions](../design/decisions/cluster.md).

## The scripts

Written whole into the Run's `run/` at each launch, with `slurm.json`, the merged `[slurm]` the overseer reads:

| Script | Its job |
|---|---|
| `overseer.sbatch` | `heimdall-<8 of the Run's uuid>`, `--dependency=singleton` (one overseer of a Run at a time), `--requeue`, `[slurm.overseer]` over `[slurm]` |
| `foreman.<size>.sbatch` | one a size of `[slurm] sizes`; the overseer gives the foreman's name, `--who fNN`, as it submits |
| `stage.<stage>.sbatch` | a stage that does not fit `f00`, by `[slurm.pre]` or `[slurm.finish]`; the sync by `[slurm.sync_job]` |

The launch submits the first and adds a `submitted` line with the job's id to `attempts.jsonl`; a refusal there ends the attempt, `failed`, in Slurm's words. Inside an image each script starts by the shim ([images](../setup/images.md)).

## Submitting

`submitter.py` runs in the overseer's turn; Slurm's commands run in a thread, and their answers are read in a later turn. Once `pre` is done it submits what `mix` gives for the work left, or with `spread` a foreman on each idle node `sinfo` names. A failed `sbatch` is tried again after 1, 4 and 16 minutes, but not one Slurm's words say can never succeed. Every job is a row of `staff` in `work.db`.

Slurm is asked once a minute at most:

- **A pending job** is retired (`scancel --state=PENDING`, so one that starts at that moment stays) when the others hold the work left, when Slurm's reason never clears (`CANNOT_START`: the size is given up), or past `retire_after` while another is up. With none up, jobs are left to wait. A foreman pinned to a node taken meanwhile is moved to another idle one.
- **A foreman unheard** past `lost_after` is asked of `sacct`. Ended: its tasks are requeued and it is replaced, `replace` times a size. Running all the same: it is cancelled first. So no task is ever held twice.
- **Every size given up and no foreman left:** what waits fails, cause `slurm`, at no try, and the same command takes it up again.

At the Run's end every job not started is cancelled.

## Between nodes

The overseer listens on two TCP ports (`[slurm] port` and the next, or any free) as a CurveZMQ server with keys made for the Run in `run/keys/`. Only that Run's client key is admitted; any other peer is refused and logged. `live/endpoint` holds the address: `[slurm] advertise`, else what the host's name resolves to. No key is written in a log, a state file or the endpoint, nor sent from the site.

## Time limits

**A foreman** acts on `SIGUSR1`, `stop_before` its limit, or on `SLURM_JOB_END_TIME`. It says it is leaving, so it is given nothing more. A task whose estimated time still fits runs on; the others are cancelled and go back at no try. On `SIGTERM` (a preemption, a `scancel`) all go back.

**The overseer** hands over: it gives out and submits nothing more, takes back `f00`'s tasks, submits `overseer.sbatch` again with its own `submitted` line, publishes `work.db` and ends. `singleton` holds the new job until then. A refused `sbatch` is tried every 15 s, and one Slurm took all the same is found by its name rather than sent twice; with 10 s left it is a failure of the log, and `heimdall run` again goes on. The next overseer starts as a requeued one does: it asks Slurm at once about a foreman that was leaving, and one that ended meanwhile is `gone`, not lost. Jobs that waited for the old overseer's (`afterany`) are made to wait for the new one's. Until it starts, `runs` says `waiting`; a stop or kill from the command then ends the Run there. A paused Run is not handed over.

## Trying it without a cluster

`tests/fake_slurm.py` emulates Slurm's commands on one machine. `tests/drills/run.sh emulated` runs the same drills as on a site ([verify](../setup/verify.md)).
