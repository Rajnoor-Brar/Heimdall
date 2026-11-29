# P2: priority

Verified when `--priority` and `--prioritise` give the orders in the audit's 3.2 and 3.3, each worker's `queued_to` matches, and `heimdall runs` shows that order.

## P2.1 `run --queued-to JOB --priority` · S
- **Acceptance:**
  - under `queue_lock`, the new job's predecessor is JOB's queue's head, and the job that was second gets a `behind <new id>` ask, written after the new entry;
  - refused when the head has ended ("its queue has no live head: it would start at once; run it now") and when `--priority` comes without `--queued-to`;
  - in a file, `[heimdall.run] priority = true` is taken only beside `queued_to` (the same rule as `queued_to`'s, `heimdall_flags`).
- **Files:** `framework/runner/cli.py` (the parser and `PREFERENCES`), `framework/runner/jobqueue.py`, `tests/runner/test_queue.py`, `tests/runner/test_flags.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py tests/runner/test_flags.py -k priority`.
- **Seam:** `queue_run` through `test_queue.py`: A live, then B and C queued, then D with `--priority` gives the order A, D, B, C, with B's ask `behind D`.
- **Blocked by:** P1.2, P1.3.
- **Log:** 2026-11-23, `69ec63f`. `jobqueue.first_of`; `priority` is a `[heimdall]` preference beside `queued_to`. A sweep's head's followers wait behind the sweep's last run. A queue with no live head is refused.

## P2.2 `runs --prioritise JOB` · S
- **Acceptance:**
  - under `queue_lock`, three asks: JOB `behind <head>`; JOB's old follower `behind <JOB's old predecessor>`; the head's old follower `behind JOB`;
  - refused for a job that is neither queued nor held, for the head itself, and for the job already second ("already next");
  - prints the queue's new order.
- **Files:** `framework/runner/jobqueue.py` (`prioritise_run`), `framework/runner/cli.py` (the flag), `tests/runner/test_queue.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py -k prioritise`.
- **Seam:** `test_queue.py`, with the asks applied by stepping each waiter one poll. A, B, C, D, then prioritise D gives A, D, B, C; then prioritise C gives A, C, D, B.
- **Blocked by:** P2.1.
- **Log:** 2026-11-23, `233000c`. The rules are `jobqueue.prioritise(entry)`, and the command is `cli.prioritise_run(ref)`, beside `dispatch_run` and `forget_run` (P1.1's split). It also refuses while any run in the queue holds an ask not yet applied (Implementation_Notes.md). The test steps real waiters and checks the turns come A, C, D, B. The fast suite at P2's end: 2685 passed, 2 failed in `test_complete.py`; one was `--prioritise` without a completion kind (fixed, `complete.py`), the other the 150 ms timing test, red while the developer's studies held the machine at load 49 (it passed in the suite before, at P1's end).
