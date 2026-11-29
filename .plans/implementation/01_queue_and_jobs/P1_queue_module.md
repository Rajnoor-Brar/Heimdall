# P1: the queue module

Verified when the queue code lives in `runner/jobqueue.py`, `--queued-to` puts a job last in its queue, and a `behind` ask moves a waiting worker.

## P1.1 The queue's rules out of `cli.py` · S
- **Acceptance:**
  - `wait_turn`, `_queue_say` and `_queued_fields` are in `runner/jobqueue.py`, with rank 3 in `RANKS`; `jobqueue` imports only `runs` and `errors`;
  - `forget_run`'s and `dispatch_run`'s ask writing is `jobqueue.ask_cancel(entry)` and `jobqueue.ask_dispatch(entry)`; the commands stay in `cli`;
  - behaviour unchanged, and `test_imports` passes.
- **Files:** `framework/runner/cli.py`, new `framework/runner/jobqueue.py`, `framework/runner/__init__.py` (`RANKS`), the tests patching a moved name (`grep -rn "cli\.\(wait_turn\|_queue_say\|_queued_fields\)" tests/`).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py tests/runner/test_runs.py tests/runner/test_imports.py`, and `grep -n "^def wait_turn" framework/runner/cli.py` prints nothing.
- **Seam:** the existing queue tests, unchanged but for where they patch. This is a move, so no new test.
- **Blocked by:** none.
- **Log:** 2026-11-23, `e3a8ee6`. `jobqueue.py` at rank 3, its row in `runner.md`'s rank table (the developer's standing yes). Queue, runs, flags, detach and imports tests pass.

## P1.2 `--queued-to JOB` puts the job last · S
- **Acceptance:**
  - the new job's predecessor is the tail of JOB's queue (`runs.queue_of(entries, JOB's queue)[-1]`) at acceptance, read and written under `runs.queue_lock()`;
  - a sweep queued to JOB has its head behind that tail;
  - `heimdall runs` then shows the order that starts.
- **Files:** `framework/runner/runs.py` (`queue_lock`), `framework/runner/jobqueue.py` (`tail_of(entry)`, `_queued_fields`), `framework/runner/cli.py` (`queue_run` and `queue_sweep` call `tail_of`), `tests/runner/test_queue.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py -k "last or lock"`.
- **Seam:** `test_queue.py`. A new test queues B and then C to A and asserts `C.queued_to == B.id`. A second test holds `queue_lock` in one thread and finds a second acceptance waiting for it.
- **Blocked by:** P1.1.
- **Log:** 2026-11-23, `9f3c85d`. `last_of` and `runs.queue_lock` (an flock). The file-queue test changed with it: its second job waits for the first, as Q3.1 says. One combined run failed `test_detach::test_the_runs_own_view_takes_p_too`; it passed alone three times and in the next combined run (flaky, not this step's).

## P1.3 The `behind` ask · S
- **Acceptance:**
  - `runs.ask_queue(run_id, "behind", to=ID)` writes `{"ask": "behind", "to": ID, …}`;
  - `runs.queue_asked` returns the ask's dict, not only its word, and its callers are updated;
  - `wait_turn` on a `behind` ask sets `to = ID`, writes `queued_to` (and `queue`, if ID's queue differs) to its own entry, unlinks the ask file, says `now behind <ID>`, and goes on waiting.
- **Files:** `framework/runner/runs.py`, `framework/runner/jobqueue.py`, `tests/runner/test_queue.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py -k behind`.
- **Seam:** `wait_turn` driven by `test_queue.py`'s existing pattern (patched sleep, scratch registry). The ask is written between two polls, and the test asserts the entry's `queued_to` and that the ask file is gone.
- **Blocked by:** P1.1.
- **Log:** 2026-11-23, `853aa81`. `runs.queue_asked` returns the whole ask; `runs.used_up` removes it only if unchanged. The fast suite after it: 2684 passed, 11 skipped (34 min).
