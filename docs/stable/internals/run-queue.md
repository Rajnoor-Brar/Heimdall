---
id: run-queue
summary: a Run's queue of tasks, work.db: the tasks of a Run, their states, which is handed out next, leases and fences, retries, spares, recovery; there is no queue of Runs
code: framework/core/execution/workdb.py, framework/core/execution/schema.sql, framework/core/execution/order.py, framework/core/execution/quorum.py, framework/core/tools/graph.py, framework/core/execution/overseer.py
---

# A Run's queue

The queue is SQLite, `live/work.db`: the Run's tasks, what each needs, every try, the staff, the asks. The overseer is its one writer while a launch runs. It works on a copy on its own node, and publishes the whole file every `[runs] publish_every` seconds and at the end, so a reader never sees half a change and no database is locked over a network filesystem.

**There is no queue of Runs.** A launch starts at once, beside whatever else runs, and says so. Several configurations one after another are `sweep_runs`; to wait for one Run before another, use a shell: `heimdall run A --wait && heimdall run B`.

## The tasks

`graph.py` makes them from the plan, with no I/O:

| Task | Stage | Ready when |
|---|---|---|
| `pre` | `pre` | at once |
| `<point>` | `points` | `pre` is done |
| `<point>/shards/<tag>` | `points` | `pre` is done |
| `<point>/merge` | `combine` | its point's quorum of shards is done |
| `post` | `post` | every point is complete |
| `stats`, `plot`, `report` | the same | every task of the stages before has ended |
| `<point>/pack`, `sync` | the same | the point's last task has ended (`--log-packaging archive`); every earlier stage has |

A complete point gets no task. A task failed for good fails what needs it, cause `upstream`: with a failed point the launch measures and draws nothing, and `heimdall draw <AER>` draws what there is. `sync` alone runs all the same.

## A task's states

```
blocked ─▶ ready ─▶ leased ─▶ running ─▶ committing ─▶ done
             ▲         └──────── suspect ◀┘              failed · cancelled · spared
             └── requeued
```

`workdb.transition` is the only code that writes a state, and a property test holds it to this machine.

- **Order** (`[runs] order`): `finish_points` gives a merge first, then the tasks of the point with most shards done, then the costliest. `longest_first` goes by cost alone, `file` by the sweep's order.
- **Lease:** a task handed out is held for `[runs] lease` seconds, renewed by any beat that names it. Past it the task is `suspect`, and it is requeued only once its holder is known not to have it.
- **Fence:** each assignment raises it. A message with an old fence is refused, so a holder thought dead that comes back cannot record its result over the new one's.
- **Tries and requeues** are counted apart. A task's own failure costs a try, and a task has one (`tasks.max_tries`, which no key sets). One ended by the staff (a dead worker, a lost node, a time limit) costs a requeue, of which it has `[runs] requeues`.

## Spares

A point with `spares = K` has K more shards than its quorum. A spare is handed out only when nothing else is ready (`[runs] spares = "last"`), or never (`"on_failure"`). When a needed shard fails, or is cancelled, the next spare steps into its place, said by a Notice. At the quorum the merge is ready: shards still queued are `spared`, running ones cancelled.

## Recovery

An overseer that starts, the first or a later one, checks the file, then in one transaction: finds done each unit whose `.complete` is on disk, closes the launch that never ended, puts what no living foreman holds back to `ready`, and readies the merges at their quorum. A file that fails its check is a Failure `overseer.workdb_corrupt`; the points on disk are not touched by it.

`work.db` stays after the launch, as the Run's record of its tries: `status`, `show` and `log` read it.
