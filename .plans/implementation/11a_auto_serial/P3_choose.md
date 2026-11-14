# Phase 3 · Choosing, and old Runs; the round's end

### Step 3.1 · `serials.choose`; S7 in place (M)
- **Acceptance:** R7–R9. Functional §2's table, a test a row with real Runs made in scratch: a match goes in and each complete point prints today's skip line; several matching take the newest; no match takes `append_last`'s and `occupy_first`'s numbers; a matching Run with other points goes to a new serial with R7's line; a changed swept value reruns its points in place, a pooled one relinked (the old entry kept), an own one overwritten, and the line counts both; Runs without a baseline are named once. `_numbered` is gone; its tests in `test_v3.py` rewritten to the rule, each named in the commit.
- **Files:** `framework/runner/serials.py`, `framework/runner/cli.py` (`build_plans` `:483-486`, `_numbered` `:515-538` removed, `--plan`'s note `:677-678`, the run's start), `docs/live/auto-serial.md`; `tests/runner/test_serials.py`, `tests/runner/test_v3.py`, `tests/integration/test_library_share.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_serials.py tests/runner/test_v3.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_library_share.py`
- **Blocked by:** 2.1, 2.2.

### Step 3.2 · `records upgrade` writes old Runs' `config/` records; the round's end (S)
- **Acceptance:** R10. A fixture Run made with the code before 2.2 (the test makes it with `write_given` patched out, then upgrades), upgraded, is matched by a run of its config; a point with no identity left is counted; `--dry-run` writes nothing. Live doc complete (Now holds; Decisions R1–R10; Stable pages need: `errand-file` (`serial`'s forms, the rule), `results-python` (11b), `housekeeping` (`records upgrade`), `identity` (the baseline is not an identity)). The fast suite, then the slow suite alone, against 0.1. The report says: real Runs match nothing until `heimdall records upgrade <A>` is run per work dir, by the developer.
- **Files:** `framework/runner/cli.py` (`cmd_records` `:2761`), `framework/runner/record.py`, `docs/live/auto-serial.md`; `tests/runner/test_migrate.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_migrate.py -k upgrade`, then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 2.2, 3.1.

## Log
