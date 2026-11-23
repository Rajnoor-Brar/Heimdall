---
id: live-job-queue
summary: The job queue's rules in runner/jobqueue.py, --queued-to puts a job last, the behind ask, --priority and --prioritise.
affects: run-queue, watching, runs-listing, live-runs, glossary
---

# The job queue (live)

## Now holds

- The queue's rules are in `runner/jobqueue.py` (rank 3): `wait_turn` (a queued run's worker waiting its turn), `say` (its word in its log), `queued_fields`, and the asks another process writes to a waiting worker, `ask_dispatch` and `ask_cancel`. The commands that resolve a job and print (`queue_run`, `queue_sweep`, `dispatch_run`, `forget_run`) stay in `cli.py`.

## No longer holds

- `cli.wait_turn`: it is `jobqueue.wait_turn` (run-queue).

## Decisions

## Stable pages need

- run-queue: `cli.wait_turn` → `jobqueue.wait_turn`.
