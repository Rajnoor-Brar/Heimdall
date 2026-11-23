---
id: live-job-queue
summary: The job queue's rules in runner/jobqueue.py, --queued-to puts a job last, the behind ask, --priority and --prioritise.
affects: run-queue, watching, runs-listing, live-runs, glossary
---

# The job queue (live)

## Now holds

- The queue's rules are in `runner/jobqueue.py` (rank 3): `wait_turn` (a queued run's worker waiting its turn), `say` (its word in its log), `queued_fields`, and the asks another process writes to a waiting worker, `ask_dispatch` and `ask_cancel`. The commands that resolve a job and print (`queue_run`, `queue_sweep`, `dispatch_run`, `forget_run`) stay in `cli.py`.
- `heimdall run … --queued-to JOB` queues the new job **last in JOB's queue**: behind the queue's last live run (running, queued, held or paused), not behind JOB itself (`jobqueue.last_of`). Queuing B and then C to A runs A, B, C. A sweep of runs queued to JOB has its head there.
- A waiting worker takes a third ask, `behind`: `{"ask": "behind", "to": ID}` in its ask file (`runs.ask_queue(id, "behind", to=ID)`). The worker writes `queued_to` (and `queue`, and `held = false`) to its own entry, says `now behind ID`, removes the ask file (`runs.used_up`, unless a newer ask replaced it) and goes on waiting. The entry keeps its one writer. `runs.queue_asked` returns the ask as written, not only its word.
- `heimdall run … --queued-to JOB --priority` queues the new job **first in JOB's queue**: next after the run at its head (`jobqueue.first_of`), and each run that waited directly for the head is asked to wait `behind` the new job (for a sweep, behind its last run). `--priority` is a preference (`priority = true` in a `[heimdall]` table, beside `queued_to`), passed over on a look; without `--queued-to` it is refused. A queue with no live head is refused too.
- `heimdall runs --prioritise RUN` moves a queued or held run next after its queue's head (`jobqueue.prioritise`), under the queue lock, by behind asks: it behind the head, the runs that waited for the head behind it, and the runs that waited for it behind its old predecessor. It prints the queue's order once the waiters apply them (within `runs.QUEUE_POLL`). It refuses a run not queued or held, the head, the run already next, and a queue with an ask not yet applied.
- The last run is read, and the new entry written, under `runs.queue_lock()`: an exclusive `flock` on `<runs folder>/.queue.lock`, so two jobs queued at once never wait for the same run.

## No longer holds

- `cli.wait_turn`: it is `jobqueue.wait_turn` (run-queue).
- `--queued-to RUN` waits for RUN itself, so two jobs queued to one run fork its queue (run-queue, runs-listing).

## Decisions

## Stable pages need

- run-queue: `cli.wait_turn` → `jobqueue.wait_turn`; `--queued-to` puts a job last in its queue, under the queue lock; `--priority` puts it first, next after the head; `runs --prioritise` moves a waiting run there.
- runs-listing: a queue no longer forks when two jobs are queued to one run.
