---
id: decisions-staff
summary: why a Run is worked on as it is: the task graph, work.db, overseer, foremen and workers, their wire, asks, spares, chains
---

# Decisions: a Run's staff

What holds: [live runs](../../internals/live-runs.md), [the run queue](../../internals/run-queue.md), [run control](../../internals/run-control.md). On Slurm: [clusters](cluster.md).

**The graph and work.db**

- **V627** Planning knows no `"auto"` count of workers: the staff's workers decide how many points run at once.
- **V628** A merged point's merge is a task of its own, `<point>/merge`; a task's cost is max(events, 1) × cores; a stage needs every task of the stages before it.
- **V629** A relaunch takes each task nobody holds back to `blocked`, its tries and requeues reset.
- **V630** `live/work.db` is written whole: the last launch's file copied, added to in one transaction, fsynced and renamed in.
- **V635** A merge's quorum counts the shards done plus those complete before the launch, which have no task.
- **V636** The check for a live Run is made twice, the second against what the first saw, so two launches at one moment cannot both begin.
- **V643** The overseer works on a node-local copy and publishes it. A published copy that fails its check stops the start.
- **V644** A task may also go `blocked` or `ready` → `failed` (upstream), `suspect` → `running` (its holder was there after all), `done` → `ready` (its marker is gone), and any state → `done` (found complete).
- **V659** A launch releases what the last one's workers held, tries ended as requeued; what is complete with its identity is then found done.
- **V667** The process that launches writes no log: its notices go into `work.db`, and the overseer logs them.
- **V676** A point left out of a launch is marked so and left out of its totals: nobody downstream counts.

**Who does what**

- **V663** A foreman has a fixed number of workers, each running one task at a time; nothing counts free cores (the developer's). The number fits the costliest point, so every task fits a worker. Replaced V648 and V655: offers by free cores, and a task too large run alone.
- **V652** `f00`, in the overseer's own process, takes tasks of every place; another foreman takes points, shards and merges. While paused or stopping, a request for work waits.
- **V656** `f00` speaks to the overseer inside the process, by the same messages as any other foreman.
- **V666** The number of workers is given to a foreman as `--slots`, reckoned once, by who starts it.
- **V642** A worker links a library point into its Run under the point's lock. An internal task is a process of its own.
- **V647** Stage, task and chain weights are keys of the errand and configuration, read over the defaults: progress is a weighing, so it may be weighed otherwise. **V651** The overseer reads them from `work.db`.
- **V716** The overseer plans the Run again in a thread; the server that starts workers begins before it, so none inherits the planning's environment.
- **V688** The overseer writes `points.json`, once the points are through and at the end; failing at it is a warning, never the Run's failure.
- **V689** A tool's outcome carries the cross section it reported.

**The wire, and who is lost**

- **V645** A worker's death requeues its task at no try. A request with nothing ready is kept and answered later, not polled. Another Run's message is never answered.
- **V646** The overseer's clock is given to it, so its tests own time.
- **V649** Only a connection that said `Hello` is answered; what was held is sent again after a new one.
- **V650** A foreman takes its overseer for lost when a request waits past `lost_after`, or its process is dead on this host.
- **V660** A worker whose foreman is gone stops its tool and commits nothing. **V661** A foreman says goodbye before it ends its workers, one `kill_grace` for all.
- **V665** Foremen and workers take `[runs]` as they are given it; it is checked once, at the launch.
- **V671** A task handed back by its live holder keeps its fence, which moves at the next lease.
- **V638**, **V722** A tool is held by a pidfd, so a signal never reaches a process that took its number; on Linux before 5.3, a thread waits on the process and closes a pipe.
- **V724** The staff's sockets are in the first of `$XDG_RUNTIME_DIR`, `$TMPDIR` and `/tmp` that can be written.
- **V731** A foreman that waits for its first answer past `orphan_after` ends.

**Asks, the end, spares, chains**

- **V653** Stop, kill, pause, resume, cancel and foremen are files in `live/asks/`; each launch's are kept with its logs, and one that cannot be done is kept as refused.
- **V654** At the end the state files move to the launch's logs once every foreman has left: `live/` keeps `work.db` alone.
- **V712** Spares go last (the developer's): with shards complete, those the quorum still needs run and the rest wait; a failed shard calls one up.
- **V709** `--keep`, `--restat` and `--redraw` are the launch's, in no identity (over V697). `keep logs` is `verbose`, `keep journal` is `traces`.
- **V710** A sweep over runs is a chain: one process begins every Run, then starts them in order; on Slurm each overseer waits for the last. A reused process number or a reboot is not taken for the chain. Replaced V703, and V236 and V237's queue of waiting workers.

**The logs**

- **V631** The widths of the ids `fNN` and `wNN` are fixed at the launch by the most there may be.
- **V632** Every sentence of the log is in a catalogue, by code; a retired code is an alias. **V658** A clean task writes no record at the default intensity.
- **V633** A packed point is one Parquet, a row group a shard; if its rows do not match, it is deleted and the logs kept: never both.
