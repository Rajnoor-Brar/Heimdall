# P1: no ask replaces a pending one (I-186)

Live doc: `docs/live/queue-asks.md` (`affects: run-queue`, `issue: I-186`). It holds the rule: a pending ask is never replaced, and a writer that would replace one is refused. Its decision note is V441.

## P1.1 The failing test, with real workers (S)
- **Acceptance:** a slow test reproduces review E's run. `head` is detached, `x --queued-to head`, then `runs --cancel id:<x>`, then `run y --queued-to head --priority` within the poll.
  - It asserts the priority ask is refused (exit 2, "still taking an ask").
  - It asserts `x` ends cancelled and never ran.
  - It fails on `b86261e`.
- **Files:** `tests/integration/test_detached_runs.py`, with its own fixtures (`where`, `named`, `heimdall`), marked `slow`.
- **Check:** `python -m pytest -q tests/integration/test_detached_runs.py -k cancel_then_priority`, which fails before P1.2.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `d5c3cec`: the waiter is SIGSTOPped while the asks are written, so the race review E hit by chance is held open (the poll cannot apply the cancel first). On `2f1f1f4` it failed: `assert (0 == 2)`, the priority run printed `first in … (before <x>)`. The test file's `entries()` now skips `.queue.json` (an ask is no entry), which the test's reads needed.

## P1.2 One guarded ask writer (M)
- **Acceptance:**
  - `jobqueue.ask(entry, word, **extra)` writes every ask: it takes `runs.queue_lock()`, unless its caller already holds it (a `locked=True` argument), and refuses when `runs.queue_asked(entry.id)` is not None.
    - The refusal is a `HeimdallError` naming the run and its pending ask, with the hint "try again in 5 s" (`runs.QUEUE_POLL`).
  - `ask_dispatch`, `ask_cancel` and `ask_hold` go; their callers call `ask`. Callers: `grep -rn "ask_dispatch\|ask_cancel\|ask_hold\|ask_queue(" framework`.
  - `queue_run` and `queue_sweep` check every waiter they will move behind for a pending ask *before* `configuremod.commit`, under the same lock, and then write with `locked=True`.
  - `stop_job` checks its followers before the SIGINT, so a refused `--hold` stops nothing.
  - `prioritise` keeps its own refusal and writes through `ask`.
  - A sweep that never began cancels its own fresh members through `ask`, which finds nothing pending.
  - `runs.ask_queue` stays the file's low-level writer, called only by `jobqueue.ask`. A test greps for any other caller.
- **Files:** `framework/runner/jobqueue.py`, `runs.py`, `session_queue.py`, `cli_runs.py`, the docstrings naming the old functions; `tests/runner/test_queue.py`.
- **Check:** `python -m pytest -q tests/runner/test_queue.py tests/runner/test_runs.py tests/runner/test_flags.py tests/runner/test_live.py`, then P1.1's check, which now passes.
- **Seam:** `jobqueue.ask`, in a unit test per writer:
  - a pending `cancel` makes `dispatch`, `hold`, `behind` and a priority queueing each refused, and leaves the file as it was;
  - with no ask pending, each writes.
- **Blocked by:** P1.1.
- **Log:**
  - 2026-11-29, `6aebafa`: `jobqueue.ask(run_id, word, *, locked=False, **extra)` and `refuse_pending(ids)`; an id, not an entry, since most callers hold ids (Implementation_Notes). Check: 255 passed; P1.1's check passed (3 with the queue tests); the fast runner suite 2919 passed, 11 skipped. `test_dispatch_and_cancel_…` asserted a cancel over a pending dispatch: it now asserts the refusal, then the cancel once the dispatch is used up. `begun` and a failed sweep cancel through `_cancel_own`, which says a pending ask rather than raise, so the worker is still ended.

## P1.3 The live doc and the queue page's claim (XS)
- **Acceptance:**
  - `docs/live/queue-asks.md` holds the rule and V441: "A queue ask never replaces a pending one: the writer is refused, try again after the poll."
  - Its "Stable pages need" names `run-queue.md`'s section on asks.
- **Files:** `docs/live/queue-asks.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P1.2.
- **Log:**
  - 2026-11-29, `6aebafa` (with P1.2, its doc in the same commit): `docs/live/queue-asks.md`, V441; `heimdall build --framework docs`, `test_docs` 583 passed. Code cites V441, not I-186 (`test_no_code_cites_a_page_by_its_old_place`).
