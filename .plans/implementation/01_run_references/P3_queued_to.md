# Phase 3 · `queued-to` in a file

Verified when: [Functional §2](../../design_plans/01_run_references/Functional.md)'s done-when holds, the live doc says so, and the full suite matches the baseline.

### Step 3.1 · The key is allowed, and resolved like the flag (S)
- **Acceptance:**
  - `queued_to` leaves `NOT_PREFERENCES`' targets (`cli.py:3217`) and joins `PREFERENCES` (`:3211`); `_flag_value` accepts `false` for it (R4).
  - `[heimdall.run] queued-to = 2` with `[2]` live queues behind `[2]`, by `queue_run` unchanged. With nothing at `[2]`, it is refused: `[heimdall.run] queued-to = 2 names no live run`, hint `--set heimdall.run.queued-to=false runs it now`.
  - `--queued-to 3` typed wins over the key. `--set heimdall.run.queued-to=false` runs it now.
- **Files:** `framework/runner/cli.py` (`PREFERENCES`, `NOT_PREFERENCES`, `_flag_value`, `queue_run` `:1055` for the refusal's wording when the value came from the file); `tests/runner/test_flags.py`; `tests/runner/test_queue.py`.
- **Test seam:** `test_flags.py` for `heimdall_flags` and `config_flags` on a scratch errand file; `test_queue.py` for `queue_run` with a scratch registry, the spawn stubbed with `runs.spawn`'s signature.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_flags.py tests/runner/test_queue.py`
- **Blocked by:** 1.2.

### Step 3.2 · A look passes over it; a relaunch ignores it (S)
- **Acceptance:**
  - `run --plan`, `--why`, `--show-config` and `--only plot` with the key print the pass-over line once and queue nothing (R6). A typed `--queued-to` with them is refused as today.
  - `relaunch_entry` adds `--set heimdall.run.queued-to=false` (R5). A relaunched run of a file with the key does not wait.
  - `docs/live/run-references.md` gains the key's rules (Now holds; Decisions R4–R6). `heimdall docs` regenerates `reference/`, and the regenerated files are in the commit.
- **Files:** `framework/runner/cli.py` (`cmd_run` near `:927`, `relaunch_entry` `:2226`); `docs/live/run-references.md`; `docs/reference/` (regenerated); `tests/runner/test_queue.py`, `tests/runner/test_flags.py`.
- **Test seam:** the relaunch's argv, read from a `runs.relaunch` stub with its real signature; the pass-over line from `capsys`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py tests/runner/test_flags.py tests/runner/test_docs.py`
- **Blocked by:** 3.1.

### Step 3.3 · The full suite and the round's report (XS)
- **Acceptance:**
  - The fast suite, then the slow suite alone, with no other run live (I-129). Each count is compared with 0.1's and any difference explained.
  - Progress is current; each closed item is marked in the design files; the report lists the commits, what now holds, and the open Implementation_Issues.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Files:** this round's files only.
- **Blocked by:** 2.2, 3.2.

## Log
- **3.1 done.** `queued_to` is in `PREFERENCES` and out of `NOT_PREFERENCES`' targets; `_flag_value` gives `False` for it (R4). `config_flags` records what it set in `args.from_file`, and `queue_run` turns a refused reference from the file into `[heimdall.run] queued-to = N names no live run: …`, hint `--set heimdall.run.queued-to=false runs it now`. A worker never takes the key from its file (below). New tests `test_flags.py::test_queued_to_is_a_preference_false_is_none_and_the_command_line_wins` (on the old code: `a target … which a file does not set`) and `test_queue.py::test_queued_to_in_the_file_queues_and_one_naming_no_live_run_is_refused`, on a scratch `Demo/jetsq` (Demo/jets with the key) removed after. Check: `test_flags.py test_queue.py`, 37 passed.
- **3.2 done.** In `_cmd_run`, a look (`nothing_runs`) with the key from the file sets `queued_to` to none and prints `heimdall: [heimdall.run] queued-to passed over: this command queues nothing` once; a typed `--queued-to` with a look is refused as before (R6). `relaunch_entry` adds `--set heimdall.run.queued-to=false` when the relaunched file (the snapshot's, or the work dir's for a run that never began) sets `queued-to` in `[heimdall]` or `[heimdall.run]` (R5, narrowed: Implementation_Notes). Live doc grown (V302–V304); `MAP.md` regenerated (`reference/` had nothing to change). New tests: `test_queue.py::test_a_look_passes_over_queued_to_in_the_file_and_refuses_a_typed_one` (`--plan`, `--why`, `--show-config`; `check` and `status` say nothing of the key), `test_live.py::test_a_relaunch_of_a_file_with_queued_to_never_waits`. `--only plot` shares the `nothing_runs` branch and is not run here: it needs a Run's records. Check: `test_queue.py test_flags.py test_docs.py test_live.py`: the two baseline failures only.
