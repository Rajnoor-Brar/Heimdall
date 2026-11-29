---
id: live-queue-asks
summary: a queue ask never replaces a pending one; every ask goes through jobqueue.ask, under the queue lock
affects: run-queue, runner
issue: I-186
---

# Queue asks never replace a pending one (live)

## Now holds

- Every ask to a waiter (`dispatch`, `cancel`, `hold`, `behind`) is written by `jobqueue.ask`, under `runs.queue_lock()` (`locked=True` from a caller already holding it). `runs.ask_queue` stays the file's low-level writer, called by `jobqueue.ask` alone.
- An ask its worker has not yet applied refuses any new one (`jobqueue.refuse_pending`): the error names the run and its pending ask, with the hint "try again in 5 s" (`runs.QUEUE_POLL`), and the ask file is left as it was.
- `run --queued-to … --priority`, a sweep's too, checks every waiter it would move behind before it configures anything: a refusal leaves no Run, no entry. `stop --hold` checks the followers it would hold before the SIGINT: a refusal signals nothing.
- A run that never began, and a sweep's members queued before it, are cancelled through `jobqueue.ask`; an ask already pending there is said, and the worker is ended as any that does not leave.

## No longer holds

- `jobqueue.ask_dispatch`, `ask_cancel` and `ask_hold`: gone into `jobqueue.ask`.
- A `--priority` queueing or a `stop --hold` wrote over a pending cancel or dispatch, and a cancelled job could run (review E's D1).

## Decisions

- **V441** A queue ask never replaces a pending one: the writer is refused, try again after the poll. A second slot would change the ask file's format, and a 5 s retry is cheap; `prioritise` already refused so.
- **Off the plan** (round 13's implementer, awaiting the developer's yes): `jobqueue.ask` takes a run's id, not its entry, since every caller holds ids only; and a cancel a command writes for its own never-begun run says a pending ask instead of raising, so the worker is still ended.

## Stable pages need

- `run-queue` (`internals/run-queue.md`): its "Waiting" paragraph names `jobqueue.ask` as the one writer and the refusal; "Dispatch, cancel, prioritise, hold" drops `ask_hold`, and says `--priority` and `--hold` refuse over a pending ask.
- `runner` (`internals/runner.md:42`): `jobqueue.py`'s row names `ask`, not `ask_dispatch`, `ask_cancel`.
