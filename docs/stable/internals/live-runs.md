---
id: live-runs
summary: a launch and its staff: initiator, overseer, foremen, workers; the wire between them; what happens when one of them dies; the end
code: framework/core/execution/initiator.py, framework/core/execution/overseer.py, framework/core/execution/foreman.py, framework/core/execution/worker.py, framework/core/execution/supervisor.py, framework/core/execution/wire.py, framework/core/execution/keys.py, framework/core/execution/sizing.py, framework/schemas/defaults/runs.toml
---

# A launch and its staff

`heimdall run` plans in the command typed, writes the launch, starts an **overseer** in a session of its own, and has no further part. The overseer owns the Run's queue of tasks. **Foremen** hold a fixed number of **workers**, and a worker runs one task at a time. On one machine there is one foreman, `f00`, inside the overseer's process; on Slurm each foreman is a job.

```
heimdall run ─ writes configs/, live/work.db ─ starts ─▶ overseer (+ f00)
                                                          ▲  ▼  ZeroMQ
                                       foreman f01 … fNN ─┘  └─ workers w_01_001 … ─ tools
```

The queue and its rules: [run-queue](run-queue.md). Files: [run-tree](run-tree.md). What a user asks of a live Run: [run-control](run-control.md). Slurm's part: [slurm-staff](slurm-staff.md).

## The initiator

`initiator.initiate` plans the Run ([run-flow](run-flow.md)) and refuses, leaving nothing behind, whatever would refuse it later; a Run whose last launch may still be live too. Then it writes `configs/` (staged in `configs.new/`), makes or extends `live/work.db`, makes `logs/<attempt>/`, and appends the `begin` line to `logs/attempts.jsonl`. `start` starts `heimdall staff overseer <AER> --attempt N` (on Slurm, `sbatch`es its script) and appends the `submitted` line. `follow` opens the app, or prints plain lines with `--wait`.

A relaunch adds to the same `work.db`: complete points are skipped, and a launch that began and never ended is closed `lost`, what it held going back to the queue.

`sweep_runs` is a chain (`chain.py`): every configuration is checked before any starts; then each is its own Run, one after another. On Slurm every overseer is submitted at once, each `afterany` the one before.

## The overseer

One asyncio process. It takes `live/overseer.lock`, works on a node-local copy of `work.db`, and binds its sockets; `live/endpoint` says where, with a `seq` one more than the last overseer's. Each turn handles every waiting message in one transaction, then answers: no answer leaves before its change is committed. A request heard twice is answered from `work.db` as the first time.

## A foreman

It reads `live/endpoint`, says `Hello` with the tasks it still holds, and is told its number, settings, and which of those tasks to keep. Its workers are `forkserver` processes, or coroutines with `[runs] workers = "inline"`. How many is fixed at its start (`sizing.py`): `[local] workers`, or as many as fit its Slurm job's CPUs. A free worker's `Want` goes up one at a time; nothing is fetched ahead.

## A worker

1. **Want**, and is assigned a task with a **fence**, a number one higher at each assignment.
2. **Prepare:** the Run planned from its own `configs/`, never today's files. A task whose identity is no longer the plan's (a binary rebuilt since) fails, cause `changed`. The point's lock is taken without waiting; held by another Run, the task is `Busy` and comes back after `busy_wait`.
3. **Compute:** each group of tools through the supervisor, each tool's output into its log. An internal stage (`stats`, `plot`, `report`, `pack`, `sync`) is one subprocess, `heimdall stage …`.
4. **Commit** in two steps: `provenance.json`, then the overseer is asked. Only after its `CommitOk` are `identity.json` and, last, `.complete` written. A worker whose fence is no longer the task's is denied and writes nothing more, so a task that ran twice is recorded once.

**The supervisor** runs each tool in its own process group, held by a pidfd; it waits on events and never polls. How failures are attributed: [failures](failures.md). The kernel kills a tool when its worker dies, so none is left behind.

## The wire

msgpack structs over ZeroMQ (`wire.py`): requests on one socket pair, beats on another. `f00` speaks over `inproc`, its workers over `ipc`. On Slurm it is TCP with CurveZMQ: keys made for the Run in `run/keys/`, any other peer refused with a Warning. No key is ever logged, and `run/keys/` never leaves the machine.

A **beat** says a task's progress, its tools' counts and rates; it goes at least every `beat_max` seconds, and renews the task's lease. What the staff knows is written to `.state` files, the watcher's only source ([views](views.md)).

## When one dies

| What dies | What happens |
|---|---|
| a tool | the point fails: its own failure is final in this launch, and the next launch runs it again |
| a worker | its foreman starts another in its place, at most `[runs] respawn` times; the task goes back to the queue, no try spent. One that leaves with exit 0 is given two seconds for its `Bye` to be read first |
| a foreman | unheard for `[runs] lost_after` it is `lost`, and its tasks are requeued; on Slurm only once `sacct` says its job has ended, and another is submitted |
| the overseer | foremen keep their tasks running, hold what they have to say, and join the next overseer by the new `seq`. After `[runs] orphan_after` they quit. On Slurm the job is requeued; on one machine `heimdall run <AER>` again |
| the terminal | nothing |

A task the staff requeued more than `[runs] requeues` times fails, cause `requeues`: something kills whatever holds it.

## The end

With nothing left, or a stop and no task held, the overseer tells the foremen to quit, writes `points.json`, records the verdict (`done`, `failed`, `stopped`) in `work.db` and as the `end` line of `attempts.jsonl`, and moves the `.state` files and asks into `logs/<attempt>/`. `live/` is left holding `work.db` alone.

`[runs]`, every key with its default: [files](../../reference/files.md). A slower shared filesystem wants larger `state_every`, `publish_every` and `lost_after`.
