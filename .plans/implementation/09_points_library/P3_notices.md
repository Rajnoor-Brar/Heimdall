# Phase 3 · What the user is told; the round's end

### Step 3.1 · `--plan` names the Runs a rerun changes (S)
- **Acceptance:** R5. `heimdall run <A>/<E> --rerun --plan` of an errand whose point another Run links prints the lines; without `--rerun`, nothing.
- **Files:** `framework/runner/cli.py` (the plan's listing; `pool_points`' index reading factored for both); `tests/integration/test_library_share.py`.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_library_share.py -k rerun`
- **Blocked by:** 2.1.

### Step 3.2 · The cluster's line (XS)
- **Acceptance:** R6. `heimdall cluster --dry-run` of a pooling config prints it once; of `library = false`, not at all.
- **Files:** `framework/runner/cluster.py` (`submit` `:215`) or `cli.cmd_cluster` (`:1774`); `tests/runner/test_cluster.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_cluster.py -k library`
- **Blocked by:** 2.1.

### Step 3.3 · The live doc, the full suite, the report (XS)
- **Acceptance:** `docs/live/library-default.md` complete: Now holds the default and the own-folder rule; Decisions R1–R6; Stable pages need: `outputs` (the `cp -rL` sentence), `housekeeping` (the lock on a cluster file system), `settings-errand`; and a sentence that I-135 does not block this. The fast suite, then the slow suite alone, against 0.1; Progress current; the report, which says R7's issue is for the close.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 3.1, 3.2.

## Log
