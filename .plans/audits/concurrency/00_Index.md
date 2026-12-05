# Audit · concurrency (2026-12-05)

Stage 1 ([work](../../../docs/rules/work.md) § Auditing), at the developer's ask: "review concurrency handling (multithreading, parallelism, sharding, jobs, queues) across the framework". Read from the code at `d55fb36`. Nothing was run and no code changed.

Files read:
- the scheduler and points: `runner/execute.py`, `record.py`, `stopping.py`, `session_signals.py`;
- the registry and queue: `runs.py`, `runs_recorder.py`, `jobqueue.py` (by its callers), `session_queue.py`, `docs/stable/internals/run-queue.md`;
- events and status: `events.py`, `status.py`, `watch.py`;
- writing files: `fileio.py`, `record_snapshot.py`, `library.py`;
- drawing and the cluster: `stages.py`, `draw/pool.py`, `cluster.py`, `site.py`, `config.py`.

`grep` for threads, process pools, `flock`, signals, sockets and `os.cpu_count` across `framework/` found every place below.

## How it works, in one paragraph

A run is one process. Its points run on threads (`run_points`, `parallelism` at once, a live cap from `runs --jobs`), and each point's tools are processes of their own process group, joined by FIFOs. A reader thread per tool drains its output and emits onto the run's event bus. One session runs a point at a time, by an `flock` on its `.lock` (`PointLock`), which the kernel frees when the process ends; a library entry's lock is shared by every Run that pools it. Elsewhere:
- **Prepare caches:** a thread lock and an `flock` each.
- **The registry:** one JSON file per run, each with one writer, written through a temporary file and a rename.
- **The queue:** waiting worker processes that poll; a queue `flock` guards reading the queue's last run and writing a new entry.
- **Live views:** a socket hub whose per-client queues drop a client that stops reading.
- **Drawing:** a forkserver process pool, and one drawing of a folder at a time (`flock`, refused when held).
- **On Slurm:** jobs chained `afterok`/`afterany`; an array task runs one point.
- **Sharding** (`shards = K`): K copies of a table, each reading its share of the events, merged by the folder's merge tool as a group of its own.

## Findings, by score

Score = (impact + risk) × (6 − effort), the tech-debt scale of the cluster audit. Evidence in each file.

| # | Finding | Sev | Verdict | Score | Overlaps |
|---|---|---|---|---|---|
| K1 | A point another session completed after this one began is run again | P2 | confirmed by reading | 35 | — |
| K7 | On a login node, `run --here` beside a live submission of the same Run: neither refused nor locked | P3 | confirmed by reading | 25 | V516, round 39 |
| K3 | Cores counted from the machine, not from what the process may use (`taskset`, a cgroup) | P2 | confirmed by reading | 24 | cluster audit A2 (open) |
| K2 | A point waiting on a prepare cache's lock does not hear a stop | P3 | confirmed by reading | 20 | — |
| K4 | File-writing bus subscribers run on the emitting thread, under the bus lock | P3 | confirmed by reading; impact plausible | 12 | — |
| K5 | Temporary file names carry no host | P3 | plausible | 10 | — |

Files: [01 correctness](01_correctness.md) (K1, K2, K5, K7) · [02 cores](02_cores.md) (K3) · [03 events](03_events.md) (K4).

## What holds (checked, no finding)

- **FIFO chains:**
  - each tool has its own process group;
  - the first nonzero exit is blamed, never a SIGPIPE death;
  - a grace, then SIGTERM, then SIGKILL;
  - consumer counts are checked against the producer's sidecar;
  - `.partial` stays until every check has passed (`execute.py:1-14`, `run_group`).
- **`PointLock`** is non-blocking, or polled under `wait` with the stopper heard (`record.py:399-415`). The holder's `{host, pid, since}` is written after the lock is taken. Twins within one Run wait and are then taken from the library (`run_points`, `run_point`).
- **Signals only set flags.** SIGUSR2's control file is read on a thread, "never in the handler itself" (`stopping.py:26`, `session_signals.py`). The main thread waits on the pool with a 0.5 s timeout, so SIGINT gets in (`execute.py:136`).
- **The live `--jobs` cap** is read at each dispatch, and `--force` sheds the least advanced points back into the todo list (`execute.py:126-131`, V484).
- **The registry** keeps one writer per entry, and in a worker that holds: the Recorder's writes are serialised by its own lock and stop at `close()` before `finish`. Another process writes only an entry whose process has ended (`--resume`, `--forget`, a signal death). Writes are atomic (`fileio.write_atomic`).
- **The queue:**
  - the last run is read and the new entry written under `queue_lock`;
  - asks are files with one writer, and an ask never replaces one not yet applied;
  - a waiter that dies reads `lost`, and its queue survives a reboot through `--resume-queue` (run-queue.md).
- **The hub** never blocks the bus (`put_nowait`). A client that stops reading is cut off and told; closing lingers at most 2 s (`events.py:447-534`).
- **The draw pool** is a forkserver with matplotlib preloaded. Its workers ignore SIGINT, and a broken pool is made again, with the jobs that were running rerun one at a time (`draw/pool.py:1-17`). `drawing()` refuses a second drawing of one folder and names its holder (`stages.py:375-405`).
- **The library index** is appended under an `flock` (`library.py:188-213`). On NFS the lock also makes the append safe across nodes, where `O_APPEND` alone would not be.
- **On Slurm:**
  - array tasks do not write the Run's `config/` (`writes_snapshot`, `session_plan.py:344-348`), and jobs write no registry entry (`runs.begin`);
  - a second submission is refused while the last one's jobs are live (`cluster.refusals`);
  - `threads = 0` is refused there, the swept form too (`config.py:416-419`, `cluster.identity_refusals`).
- **A sweep of runs** is a queue of runs, one after another. They share no core budget, so there is no budget to race over (run-queue.md).

## Not read, for a later pass

- Threads inside the tools (Pythia's, a merge tool's): the tools' own, outside the framework.
- BLAS and OpenMP threads in the draw pool's workers and in stats' fits. No `OMP_NUM_THREADS` is set anywhere in `framework/`, so N workers could each start a BLAS pool. To measure: a stats pass's thread count, under `taskset`.
- The dealer that shares events among shards (`deal`): a slow shard holds back the others, which costs throughput, not correctness. Not measured.
