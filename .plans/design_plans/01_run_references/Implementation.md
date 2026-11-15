# 01 · Implementation method

Each step: one concern, one commit, its test failing on the old code first, and its live doc in the same commit. Run pytest directly with the stack loaded, one session at a time (invariants).

## P1 · The resolver

### Step 1.1 · `run_ref` with the form table (S)
- **Acceptance:** each row of [Functional](Functional.md) §1's table holds. No substring match remains.
- **Files:** `framework/runner/cli.py` (`entry_of` → `run_ref`, its callers `again_run` and the other `runs` actions), `framework/runner/house.py` if the pid lookup moves there.
- **Test seam:** `tests/runner/test_runs.py` and `test_queue.py` already call `cli.entry_of` with fake registries (`test_queue.py:227`). New tests sit beside them: digits past the list with an id ending in them (refused, the hint names `id:`); `1114` that only a date contains (refused); `pid:` of a live worker; `p12` (refused); two tail matches (listed). A fake entry has the real `runs.RunEntry` type (invariants).
- **Check:** `pytest tests/runner/test_runs.py tests/runner/test_queue.py -q`
- **Blocked by:** none.

### Step 1.2 · Every option takes the forms (S)
- **Acceptance:** `--resume`, `--forget`, `--dispatch`, `--again`, `--resume-queue`, `-i` and `run --queued-to` all go through `run_ref`. `--resume` is no longer `type=int`.
- **Files:** `cli.py` (parser at `:279-300`, `:72`; the actions).
- **Test seam:** one parametrised test that each option, given `pid:<n>` and `id:<tail>`, reaches the same entry.
- **Check:** `pytest tests/runner/test_runs.py -q -k ref`
- **Blocked by:** 1.1.
- **Live doc:** `docs/live/run-references.md`. Now holds: the grammar. No longer holds: "digits past the list may be an id's tail"; substring matching. Decisions: the ones in [00_Plan](00_Plan.md)'s log.

## P2 · `watch` and `stop`

### Step 2.1 · `-i` and `--pid` as references; the positional (S)
- **Acceptance:** `heimdall watch 2` follows `[2]`. `stop pid:N` equals `stop --pid N`. A config positional still works. `watch 2 cfg` is refused.
- **Files:** `cli.py` (`cmd_watch`, `cmd_stop`, `running_at` at `:2204`, parser `:265-266, :341-342`).
- **Test seam:** `tests/runner/test_runs.py` for the resolution; `tests/integration/test_detached_runs.py` holds one real detached run for `watch N`. Say in the round whether that test fakes the worker.
- **Check:** `pytest tests/runner/test_runs.py tests/integration/test_detached_runs.py -q`
- **Blocked by:** 1.2.

### Step 2.2 · Completion offers the forms (XS)
- **Acceptance:** TAB after `--again ` offers the live numbers and `id:`; after `pid:`, the live pids.
- **Files:** `framework/runner/complete.py`.
- **Test seam:** `tests/runner/test_complete.py`.
- **Check:** `pytest tests/runner/test_complete.py -q`
- **Blocked by:** 2.1.

## P3 · `queued-to` in a file

### Step 3.1 · The key allowed, resolved like the flag (S)
- **Acceptance:** `[heimdall.run] queued-to = 2` queues behind `[2]`. A key naming no live run is refused, naming the key and `--set heimdall.run.queued-to=false`. The flag wins over the key.
- **Files:** `cli.py` (`NOT_PREFERENCES` at `:3217`; the preference application at `:3275-3290`; `cmd_run`'s queue branch at `:1056-1074`).
- **Test seam:** `tests/runner/test_flags.py` (preferences) and `test_queue.py` (the queue).
- **Check:** `pytest tests/runner/test_flags.py tests/runner/test_queue.py -q`
- **Blocked by:** 1.2.

### Step 3.2 · A look passes over it; a relaunch ignores it (S)
- **Acceptance:** `--plan`, `--why`, `--show-config`, `check`, `status` and `--only plot` print the pass-over line and do not queue. `--resume`, `--again` and `--resume-queue` relaunch with `--set heimdall.run.queued-to=false`, and the relaunched run does not wait.
- **Files:** `cli.py` (the relaunch builders near `:1130`; the look commands).
- **Test seam:** `test_queue.py`: a relaunch's argv holds the `--set`; `test_flags.py`: the pass-over line.
- **Check:** `pytest tests/runner/test_queue.py tests/runner/test_flags.py -q`
- **Blocked by:** 3.1.
- **Live doc:** `docs/live/run-references.md` gains the key's rules. The settings reference is regenerated (`heimdall docs` regenerates `reference/`).

## Stop rule

A failing check outside the step's scope gets an `Implementation_Issues.md` entry with its output. The step is marked `blocked`, and the round goes on with the next unblocked step.

## The full suite, at the round's end

`pytest -q` (fast), then the slow suite alone, each with nothing else running that lists live runs (I-129).
