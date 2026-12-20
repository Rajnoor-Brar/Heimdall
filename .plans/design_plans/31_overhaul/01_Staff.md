# 31 · 01 · The staff

The processes of a launch, who starts whom, what they say to each other, and what happens when one of them dies. Written for the recommended gate answers (G3 a, G6 a, G7 a, G8 a, G9 a); a different answer changes the section it names.

## Who is who

| Role | How many | Where | Lives | Owns (sole writer) |
|---|---|---|---|---|
| **Initiator** | 1 a launch | where `heimdall run` is typed (login node or workstation) | seconds | `configs/`, `run/` scripts and keys, the first `work.db`, its `attempts.jsonl` line |
| **Overseer** | 1 a Run at a time | a Slurm job (`[slurm.overseer] cpus`, 2) or a detached process | the launch | `work.db`, `live/overseer.state`, `staff/overseer.<seq>.avro`, the run-level stages |
| **Foreman** | 1 a Slurm job, plus `f00` inside the overseer | a node | its job | `live/foremen/f<NN>.state`, `staff/f<NN>/foreman.avro` |
| **Worker** | 1 a slot of a foreman | the foreman's node | the foreman's life | its task's folder `points/<p>/…`, its tools' logs, `staff/f<NN>/w_<NN>_<MMM>.avro` |
| **Stage process** | 1 an internal task (R6) | its worker's node | the task | that stage's outputs (`stats/`, `plots/`, `reports/`, a pack's Parquet), as today's stage commands |
| **Watcher** | any | anywhere the records are visible | while looked at | nothing: it reads |

## Names

Every staff id is a number padded to a width fixed for the whole attempt, so ids sort as text and line up in a table (D2).

- **The overseer** is `overseer`. Its log is `staff/overseer.<seq>.avro`, `<seq>` the endpoint's sequence (1 for the first, 2 for a successor), so a successor never writes into its predecessor's file.
- **A foreman** is `f<NN>`. The overseer gives the number in its `Welcome`, counting up from 1 in order of `Hello`, never reusing one within an attempt. The overseer's own foreman is `f00` on every run, direct or Slurm. A Slurm job requeued by Slurm (`SLURM_RESTART_COUNT > 0`) says `Hello` again and gets a new number, so a number always means one process's life. The job id is kept beside it (`staff.job`), and the job's own `.out` goes to `logs/<attempt>/staff/slurm/<jobid>.out`, named before the number exists.
- **A worker** is `w_<NN>_<MMM>`: its foreman's number and its slot number from 1, e.g. `w_03_017`, the 17th slot of `f03`. A worker respawned in its slot keeps the id; its log gains a part (`w_03_017.2.avro`).
- **Widths**, fixed by the initiator and stored in `work.db` `meta.id_widths` (`{"foreman": 2, "worker": 3}`), each at least 2:
  - the foreman width is the digits of the attempt's most foremen: `1 + Σ_size max_jobs × (1 + replace)`, plus the foreman jobs a stage may submit (Q3). A direct run has 1 (`f00`), width 2;
  - the worker width is the digits of the most slots any foreman may have: the largest `[slurm] sizes` entry's cores ÷ the smallest task's cores, or the machine's usable cores on a direct run.
  - An attempt's ids never change width. An ask that raises the foremen cap past what the width holds (99 at width 2) is applied up to that, with a Notice (`ask.capped`); the next attempt is computed wider. Minimum width 2 makes this rare.
- **An address** is the worker id alone: it names its foreman. `holder` in `tasks` and `tries` is a worker id, or `f<NN>` for a task its foreman runs itself (none today).

## The initiator

`heimdall run <A>/<E> <configuration> [--with slurm]`, on the machine where it is typed:

1. **Configure** (unchanged in meaning from today's `configure.configure`): load, check, expand, plan every point, identities, seeds, card checks. Any refusal ends here, nothing written.
2. **Write the Run's inputs**, after the live check (step 4's three signs): `configs/` (02 § configs), staged in `configs.new/` and renamed in. Step 4 checks again, against what this check saw, so a launch begun between the two refuses too.
3. **Make the task graph** (02 § work.db): one task a unit (an unsharded point, a shard, a merge, a pre/post/stats/plot/report stage task), its dependencies, its spec. A point whose `.complete` holds its identity is not enqueued (today's skip, read the same way).
4. **Write `work.db`** to `live/work.db.new`, then rename it in. If a `work.db` exists from an earlier launch, the new tasks are *added* to it (its history kept) inside one transaction. The old launch must have ended, which the initiator checks three ways (R1): no `live/endpoint`, or a `live/overseer.state` older than `lost_after` by the initiator's own observation of its `seq` (it waits `lost_after` once when the file is there); Slurm lists no job named `heimdall-<run uuid8>` (`squeue --name`, on a Slurm site); and `live/overseer.lock` is free (`flock`, which holds on the same host). Any one failing refuses: `a launch of this Run is still live: heimdall runs -s <AER>`.
5. **Begin the attempt**: `logs/<attempt>/`, a line `{"kind": "begin", …}` in `logs/attempts.jsonl` (02 § attempts.jsonl).
6. **Keys** (Slurm only): a CurveZMQ server key pair and one client key pair into `run/keys/` (`0600`), made fresh a launch.
7. **Start the overseer**: Slurm: write `run/overseer.sbatch` with `--job-name=heimdall-<run uuid8>`, `--dependency=singleton` and `--requeue`, `sbatch` it, and append a `{"kind": "submitted", "job": …}` line. `singleton` makes Slurm itself hold a second overseer of the Run until the first has ended, whichever host submitted it. Direct: `setsid` a `heimdall staff overseer <AER> --attempt N`, stdin from `/dev/null`, stdout and stderr to `logs/<attempt>/staff/overseer.std`.
8. **Hand over**: a terminal and not `--detach`: open the watcher on this Run. Else print where to watch and exit 0.

The initiator never touches `work.db` after step 4 nor anything in `live/` but `work.db`.

## The overseer

One asyncio process (uvloop where it loads). Its loop:

- **Start**: take `live/overseer.lock` (`flock`, non-blocking; refuse and exit 1 if held). On the cluster this guards one host only; across hosts the guard is Slurm's `singleton` and the initiator's checks (R1). Copy `live/work.db` to its node-local working copy (G3 a); **reconcile** (02 § Recovery); bind its sockets; write `live/endpoint` (02) with `seq` one more than the last; start its foreman `f00` when it has slots (`[slurm.overseer] cpus` − 1, or the machine's usable cores on a direct run).
- **Binds and advertises** (R12): it binds `tcp://*:<port>` (an ephemeral port, or `[slurm] port`), and writes into `live/endpoint` the address its hostname resolves to, or `[slurm] advertise` when set (an address, or an interface name read with `ip -j addr`). The probe checks a node reaches a node on that address (A1).
- **Stages** (Q3): a run-level task (`pre`, `post`, `stats`, `plot`, `report`, `pack`, `sync`) runs on `f00` when its cores fit `f00`'s slots. Otherwise, when it becomes ready, the overseer submits a *stage foreman*, a foreman job sized by the `[slurm.pre]` or `[slurm.finish]` table as today's pre and finish jobs are, which runs that task and leaves. A direct run has only `f00`.
- **Foremen** (Slurm): after `pre` is done, submit `n = min(max_jobs, ⌈ready work ÷ a job's slots⌉)` foreman jobs by the `[slurm]` mix (unchanged rules: `sizes`, `max_jobs`, `cores`, `spread`); replace a foreman lost while work remains (at most `[slurm] replace` times, default 3, then a Failure of that size); submit nothing once no ready or blocked work remains for foremen.
- **Assign**: on a foreman's `Want`, pick by `[runs] order` (G19) the best ready task that fits the cores offered and whose `not_before` has passed; lease it (state `leased`, `fence += 1`, `holder`, `lease_until = now + lease`), reply `Assign`. No ready task: `NoWork(retry_after)`, and the foreman's slot idles; the overseer remembers waiting slots and wakes them when a task becomes ready or a `not_before` passes (no polling storm).
- **Commit** (the barrier): see § Leases and fences. A shard's acceptance increments its point's `shards_done` in the same transaction; reaching the quorum marks the point `merging`, makes its merge task `ready`, marks its still-queued shards `spared`, and sends `Cancel` for its running spares.
- **Asks**: read `live/asks/` every `state_every`; apply (stop, pause, resume, cancel a task, change the foremen cap); move each to `live/asks/done/`.
- **Publish**: `live/overseer.state` every `state_every`; `live/work.db` every `publish_every` when it changed, and at the end (02 § Publishing, R2).
- **End**: every task done, failed, spared or cancelled, or a stop: drain (send `Drain`, wait for foremen's `Bye` or their jobs' end), write the verdict into `work.db` and an `{"kind": "end"}` line into `attempts.jsonl`, publish, remove `live/endpoint`, move the `.state` files into `logs/<attempt>/state/` (the last view, for a watcher after the fact), release the lock, exit 0. A stop leaves running tasks `cancelled` (requeued next launch); a pause is a stop that says so.

## The foreman

One asyncio process. It:

- **Joins**: reads `live/endpoint` (retrying until it exists or `[runs] orphan_after`, 30 min), connects, says `Hello` with its job, host, cores and the tasks it is still running (empty on a first start; full after an overseer change). The overseer answers `Welcome` with its foreman number (a new foreman; a known one keeps its own), the id widths, and the run's settings that matter to it (intensity, timings, its fence view of the re-announced tasks: keep or abandon each).
- **Spawns workers**: `slots` workers, each given its foreman's `ipc://` path and its id. `slots` = the cores ÷ the smallest task's cores among those it may run, capped by `[slurm] slots` when set. By `[runs] workers` (Q4): `"process"` (default) starts each as a process by `forkserver`; `"inline"` runs each as a coroutine of the foreman, over `inproc://` sockets, the way the overseer hosts `f00`. The `Worker` class is the same either way; an inline worker's tools are still subprocesses.
- **Brokers**: a worker's `Want` becomes an overseer `Want(cores_free)`; the reply's `Assign` is forwarded to *that* worker (ROUTER addressing). It never queues tasks of its own beyond the one in hand (no prefetch: tasks last minutes, a round trip lasts milliseconds).
- **Aggregates**: folds its workers' beats into its job state (02 § `.state`), beats the overseer every `beat_max` and on any lifecycle change (rate-limited by `beat_min`), writes `live/foremen/f<NN>.state` every `state_every`.
- **Walltime**: on `USR1` (today's `--signal=B:USR1@<stop_before>`; or `SLURM_JOB_END_TIME − now < [slurm] stop_before`): `Want` no more, let running tasks end if their own ETA fits the time left, else `Cancel` them (cause `requeued`, not a failure); then `Bye` and exit 0.
- **Loses the overseer** (no reply for `lost_after`): keeps running tasks, holds their outcomes, re-reads `live/endpoint` each `beat_max`; on a new endpoint, re-`Hello`. After `orphan_after` with none: cancel, log a Failure (`foreman.orphaned`), exit 3.

## The worker

One asyncio process, one task at a time:

1. `Want` → `Assign{task, fence, spec}`.
2. **Prep** (state `prep`): make `{out}` (02 § points), write cards and configs from the Run's `configs/<point>/` (never the work dir's `configs/`: R3), make FIFOs, `[prelim]` commands, prepare steps (caches keep their cross-run `flock`s). A pooled point whose library entry another Run holds (its `flock` taken, R5): reply `Busy{task, fence}` and go to 1; the overseer returns the task to `ready` with `not_before`, costing no try.
3. **Compute** (state `compute`): for an `internal` task (`TaskSpec.kind`, R6), one subprocess, `heimdall stage <stage> <AER> --attempt N --fence F`, reporting through the status pipe like a standard tool. For a `chain` task, start each group's tools at once, each with `process_group=0`, a `pidfd`, stdout/stderr on pipes, the status pipe for a standard-status tool (an inheritable fd, as today), threads pinned in its environment (`OMP_NUM_THREADS` and friends = its cores). Read every stream through the line parser (03 § Capture). A tool silent past `stall_after` or past `timeout` is killed with its group (`SIGTERM`, then `SIGKILL` after `[runs] kill_grace`, 10 s). After a group: settle (sidecars, counts, `*.partial.*` renames) as today.
4. **Wrap** (state `wrap`): `provenance.json`, `merge.json`. Then `Commit{task, fence, outcome}` and wait.
5. On `CommitOk`: write `identity.json`, then `.complete` (holding the identity) **last**, `fsync` both and the folder; `Committed{task, fence}`. On `CommitDenied`: leave everything, write nothing more, log a Notice (`task.commit_denied`), go to 1.
6. On failure at any point: the tool tail into `<tool>.<fence>.log` (03), `Failed{task, fence, outcome}`; the folder is kept whole as today. A tool killed by the kernel's OOM killer (its cgroup's `memory.events` `oom_kill` count rose while it ran, else its `SIGKILL` with no kill of ours) fails with cause `oom`.
7. On `Cancel{task, fence}`: kill the groups, `Cancelled{task, fence}`, tidy nothing.

The worker's PR_SET_CHILD_SUBREAPER is set at start, so a tool's escaped grandchildren come back to it and are killed with the task.

## The wire

ZeroMQ, msgpack bodies (msgspec `Struct`s, tagged unions). Every message carries an envelope: `run` (the Run's uuid), `from` (an address), `seq` (per sender, from 1), `sent_ms` (the sender's epoch ms, for display only; no decision compares two hosts' clocks).

| Link | Beats (PUSH → PULL, `SNDHWM` 100, dropped when full) | Requests (DEALER → ROUTER) |
|---|---|---|
| worker → foreman | `ipc://<rundir>/foreman.beats` | `ipc://<rundir>/foreman.desk` |
| foreman → overseer | `tcp://<advertised>:<port>` beats | `tcp://<advertised>:<port>` desk |
| `f00` → overseer, an inline worker → its foreman | `inproc://beats` | `inproc://desk` |

`<rundir>` is `$XDG_RUNTIME_DIR` or `$TMPDIR`, then `heimdall-<run uuid>/`, mode `0700`. Every socket has `LINGER` 1000 ms; `ZMQ_HEARTBEAT_IVL` 5 s on TCP; reconnect is ZeroMQ's own.

Requests, up (the reply in brackets):

| Message | Fields | Reply |
|---|---|---|
| `Hello` | foreman/worker id, job, host, pid, cores, slots, running `[(task, fence)]` | `Welcome{settings, keep:[task], abandon:[task]}` |
| `Want` | cores free (a foreman: per idle slot) | `Assign{task, fence, spec}` or `NoWork{retry_after_s}` |
| `Started` | task, fence | `Ack` |
| `Busy` | task, fence, what holds it (a library entry's key) | `Ack`; the task is `ready` again with `not_before` |
| `Commit` | task, fence, outcome | `CommitOk` or `CommitDenied{why}` |
| `Committed` | task, fence | `Ack` |
| `Failed` | task, fence, outcome | `Ack` |
| `Cancelled` | task, fence | `Ack` |
| `Bye` | reason | none |

Down, unasked: `Cancel{task, fence, why}`, `Drain{why}`, `Pause`, `Resume`, `Quit`. A foreman relays to the worker holding the task.

Beats, up: `WorkerBeat` and `ForemanBeat` (fields: 02 § `.state`). A beat lost is replaced by the next; a lifecycle fact is never only in a beat.

Every reply is idempotent on `(task, fence)`: a request repeated (a reconnect resent it) is answered as the first time, from `work.db`.

## Leases and fences

- **Fence**: an integer a task, incremented at each lease. Only a message whose fence equals the task's current fence changes it.
- **Lease**: `lease_until = overseer's now + [runs] lease` (120 s), renewed by any beat listing the task. Expired: the task is `suspect`, not yet free. A message with the live fence from a suspect task's holder is proof the holder lives: the task is running again.
- **Reassignment of a suspect task** needs proof its holder is gone: Slurm says the foreman's job has ended (`sacct`, at most once a minute a job), or the overseer's own in-process foreman is the holder, or the foreman says `Hello` without it. Only then `fence += 1` and the task is `ready`. A job Slurm reports running but unheard past `lost_after` is `scancel`led first, and its tasks wait for the cancel's confirmation. So no two live holders ever exist; the fence only covers a message delayed past all that.
- **Commit, two steps**: `Commit(fence)` → the overseer checks fence and state (`running`), sets `committing`, replies `CommitOk`; the worker writes `.complete` last; `Committed` → `done`. A holder lost while `committing`: the overseer reads the point's `.complete` (it is on the shared filesystem): holding this task's identity → `done`; absent → `ready` with `fence += 1`.
- The durable truth of done is `.complete`; `work.db` is the view that schedules. Each can be rebuilt from the other plus the plan.
- **An internal task has no `.complete`**: stages have none today (`stages.md`), and a stage rewrites its outputs whole when it runs again. Its commit is the same exchange with nothing written between `CommitOk` and `Committed`. A holder lost while `committing` makes it `ready` with `fence += 1`, and it runs again.

## Failure modes

| What | Detected by | Surfaced as | Recovery |
|---|---|---|---|
| A tool exits non-zero, stalls, times out, miscounts, or is OOM-killed | the worker | Error `task.failed` (tool blamed, cause), `<tool>.<fence>.log` tail | `Failed`; retried while `tries < [runs] tries` (default 1: no retry, as today) else the point fails; the run goes on |
| A worker process dies | the foreman's `pidfd` | Crash `worker.died` (signal, exit), by the foreman | its task `ready` again, `fence += 1`, cause `worker`, costing no try (R4); worker respawned (at most `[runs] respawn` = 3 a slot, then the slot is closed with a Failure) |
| A foreman's job ends (walltime, preempted, node down, node OOM) | beats stop; Slurm confirms | Error `foreman.lost` (Slurm's state and reason, its log's last line) | its tasks `ready`, `fence += 1`, cause `requeued`, costing no try; a replacement submitted if work remains |
| Every foreman size given up on a Slurm run (lost past `[slurm] replace`, or past its `sbatch` retries), none left | the overseer's tend: no foreman alive or submitted, every size given up, foremen's work waiting | Failure `slurm.no_foremen` (the sizes, the tasks failed) | the waiting tasks `failed`, cause `slurm`, at no try, their dependants `upstream`; the run ends `failed`; a relaunch takes them again |
| A task requeued by the staff again and again | `requeues` reaches `[runs] requeues` (5) | Error `task.failed` cause `requeues` | the task fails; a task that kills its node each time cannot loop |
| A pooled point's library entry held by another Run | the worker's `flock` | Notice `task.busy` | `ready` again after `[runs] busy_wait` (60 s), costing no try |
| The overseer dies | foremen's requests time out; Slurm requeues it (`--requeue`) or its successor runs | Crash `overseer.died` by the successor on reconcile; foremen log Warning `overseer.unheard` | successor reconciles (02 § Recovery); foremen re-`Hello` |
| A second overseer for the same Run | `singleton` holds it in Slurm's queue; on a direct run the `flock`; the initiator's checks | the initiator's refusal; Slurm shows the second job `(Dependency)` | none needed: it starts only once the first has ended, and then reconciles as a successor |
| No overseer comes back | foremen, after `orphan_after` | Failure `foreman.orphaned` | foremen exit; the next `heimdall run` of the Run resumes from `work.db` and `.complete` |
| Partition: a foreman alive but cut off | beats stop, Slurm says running | Warning `foreman.unheard`, then Error `foreman.lost` | `scancel`, wait for Slurm's confirmation, then requeue its tasks |
| A stale or duplicate commit | fence or state mismatch | Notice `task.commit_denied` (worker), Notice `task.duplicate` (overseer) | denied; the stale attempt's folder is left and `.complete` is never written by it |
| A spare's point reached its quorum | the quorum transaction | Notice `shard.spared` | queued spares `spared`; running ones `Cancel`led |
| Disk below `[disk] free_gb` | the overseer before each assignment; a worker on write | Error `disk.low`; Failure on write | no new assignment until space returns; a failed write fails the task |
| A task fails every try (poison) | `tries` reached | Error `task.failed` final | the point `failed`, its dependants `failed` (cause `upstream`), the rest go on |
| The initiator is interrupted | nothing written past a rename | the attempt line absent or no `submitted` line | nothing to recover: the next run starts clean |
| `sbatch` fails | its exit | Failure `slurm.submit` with its stderr | the initiator: launch not submitted; the overseer: retry 3 times (1, 4, 16 min) then a Failure of that size |
| The overseer's own `work.db` copy is corrupt | `PRAGMA quick_check` at start | Failure `overseer.workdb_corrupt` (03's catalogue; `workdb.corrupt` kept as its alias) | start from the published copy; if that too: `heimdall runs --rebuild <AER>` rebuilds from the plan and `.complete` |
| Clock skew between hosts | never compared | — | leases use the overseer's clock alone; durations are monotonic deltas |

Retries live in one layer: the overseer's `tries`, for the task's own failures, and its `requeues`, for the staff's. A foreman or worker never retries a task of its own accord; ZeroMQ's reconnects resend nothing that changes state twice (requests are idempotent by fence).

## Authorisation

- **The principal** is the user who launched the Run. A staff process trusts a peer only by holding the same keys or the same `0700` folder.
- **Inside a node**: `ipc://` sockets live in `<rundir>` (`0700`); `SO_PEERCRED` is not needed beyond the folder's mode.
- **Across nodes**: CurveZMQ. The overseer's server key and the one client key are made by the initiator into `run/keys/` (`0600`, in the user's work dir); a socket without the client key is refused by ZeroMQ's authenticator (ZAP), and the refusal is a Warning `wire.refused` with the peer's address. No key ever appears in a log or a `.state`.
- **Asks**: a file in `live/asks/` is applied only when its owner's uid is the overseer's; another is moved to `live/asks/refused/` with a Warning.
- **What a peer can do with the key**: take tasks and report outcomes. It cannot run an argv that is not in `work.db`: a task's spec comes from the overseer, never from a foreman.
