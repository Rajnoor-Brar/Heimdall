# Round 62 · P5 · The worker

Design 01 § The worker, 02 § TaskSpec and Outcome, 03 § Capture. Under Q1 a the worker plans its unit from the Run's `configs/` and runs today's point code, split at the commit.

### P5a · The toolchain supervisor (M)

- **Acceptance:**
  - `framework3/core/execution/supervisor.py` runs one group (the tools that start together):
    - each tool in its own process group (`process_group=0`), held by a `pidfd` (`os.pidfd_open`), its stdout and stderr on one pipe read by round 61's `capture`, and the status pipe an inheritable fd for a `standard` tool, as `execute.run_group` does today (`execute.py:331-383`);
    - its threads pinned in its environment (`OMP_NUM_THREADS` and friends set to the task's cores);
    - the worker process a subreaper (`prctl(PR_SET_CHILD_SUBREAPER)`, F6) from its start.
  - It ends a group as today's loop does (`execute.py:384-447`):
    - the first real failure blamed, a SIGPIPE death never the cause;
    - a tool silent past `stall_after`, or running past `timeout`, failed with cause `stalled` or `timeout`;
    - the rest given `SIGTERM`, then `SIGKILL` after `[runs] kill_grace`.
    It is asyncio, with no polling sleep: it waits on the pidfds and pipes.
  - Tests with small real scripts:
    - two tools started at once;
    - a grandchild that escapes its group is reaped and killed with the task;
    - stall and timeout give their causes;
    - a SIGPIPE consequence is not blamed;
    - OOM gives cause `oom` (A15: under a `systemd-run --user --scope` with a small `MemoryMax`, else skipped, saying why).
- **Check:** `$T3 tests3/core/execution/test_supervisor.py`.
- **Files:** `framework3/core/execution/supervisor.py`, `tests3/core/execution/test_supervisor.py`.
- **Seam:** real child processes.
- **Blocked by:** P0c.
- **Log:**
  - 2026-12-19, d0638619: `core/execution/supervisor.py` (`Group`, `Tool`, `Ended`, `sweep`, `become_subreaper`, `oom_kills`) and `core/primitives/pidfd.py`: the base's Python 3.12 has no `os.pidfd_open` (F6 wrong; Notes). 11 tests with real scripts, the OOM one under `systemd-run --user --scope -p MemoryMax=160M -p MemorySwapMax=0 -p OOMPolicy=continue`.

### P5d · The point folder, one (S)

G14 a, under Q2 a.

- **Acceptance:**
  - In the copy `core/tools/tools_point.py`, `RunFolders.logs` is gone. A point's `{out}` is `records/<R>/points/<p>/`, the folder that also holds its outcome (`.complete`, `identity.json`, `provenance.json`, `merge.json`), with a merged point's shards in its `shards/<tag>/`.
  - The tidy at a point's end keeps the outcome's four files, beside what it keeps today (`execute.py:758-770`).
  - `tests3/golden/test_plans.py` maps `records/<R>/logs/<p>` → `records/<R>/points/<p>` in the recorded argv. That mapping is the one, named in the test. Identities and seeds are compared unmapped and are equal for all 46 configurations, and `tests3/golden/test_identity_golden.py` is green. A difference stops the step (the stop rule).
  - A test plans a sharded fixture point and finds its `{out}`, its shards' and its outcome's paths in the one folder.
- **Check:** `$T3 tests3/golden tests3/core/tools`.
- **Files:** `framework3/core/tools/tools_point.py`, `record.py` where it names the folders, `tests3/golden/test_plans.py`, a test in `tests3/core/tools/`; `framework3/COPIED.toml` (`edited = true` beside each).
- **Seam:** the plan golden.
- **Blocked by:** P5a, Q2.
- **Log:**
  - 2026-12-19, 06105fb8: `RunFolders.logs` gone; `point_dirs` gives `points/<p>`. `summary.mapped` maps the one argv move in test_plans and test_graph; identities, seeds and parts compared unmapped, equal. `test_point_folder.py`. COPIED's `edited`/`split` keys. Golden and tools: 167 passed.

### P5b · The worker (M)

- **Acceptance:**
  - `framework3/core/execution/worker.py`'s `Worker` follows 01's steps 1–7 over a DEALER to its foreman's desk and a PUSH to its beats, as msgspec structs (`core/execution/wire.py`, started here: the worker's messages).
    - **Prep:** plan the unit from `configs/` (Q1 a; `HEIMDALL_CONFIGS` and `into` as `cli.py:56-79`, cached per `configs_sha256`). Refuse with cause `changed` unless the identity equals the spec's. Then today's `prepare` (`execute_prelim.py:150`) and prepare steps.
    - **Library entry:** a pooled point takes its library entry's lock non-blocking (F5). Held: `Busy{task, fence, key}` and back to `Want`.
    - **Compute:** each group through P5a, then today's `_settle` and `empty_analyses`.
    - **Wrap:** `provenance.json`, and `merge.json` for a merge task (F3); then `Commit`.
    - **After `CommitOk`:** `identity.json`, then `.complete` (its identity) last, each `fsync`ed and the folder too; then `Committed`.
    - **After `CommitDenied`:** nothing more is written; a Notice `task.commit_denied`.
    - **On failure:** the tool tail into `<tool>.<fence>.log`, then `Failed` with its `Outcome`.
    - **On `Cancel`:** the groups killed; `Cancelled`.
  - Today's `execute.py`, `execute_prelim.py` and the parts of `point_live.py` the worker needs are copied into `core/execution/point.py` and split at the commit (`split = true` in `COPIED.toml`). The point's history line (`append_attempt`) becomes the `Outcome`, which the overseer stores (02's `tries`).
  - Its streams: its own `staff/f<NN>/w_<NN>_<MMM>.avro`, and each tool's `points/<p>/[<shard>/]<tool>.<fence>.avro` (round 61's `Stream`, `capture`).
  - `framework3/core/cli/stage.py`: `heimdall stage pack <AER> --attempt N --fence F` runs `core.logging.pack`, reporting through the status pipe as 04 says. Under Q3 a any other stage name is refused naming round 64.
  - Tests, a worker under a fake foreman (a real ROUTER and PULL on `ipc://` in the test's scratch):
    - one fixture point (`Demo/jets`, 2000 events, `-D errand.events=2000`) planned by round 61's initiator. Its products in `results/`, its `provenance.json` (all but its times and the Run's own paths) and its counts equal `main`'s run of the same point. That run is the old `heimdall run`, from the worktree's `framework/bin/heimdall` as a subprocess (never an import), on the same fixture in another scratch, and is made once a session as a fixture. YODA is compared by `yoda` values and errors, ROOT by its histograms' contents, never by bytes;
    - `CommitDenied` leaves no `.complete` and no `identity.json`;
    - a held library entry gives `Busy`;
    - a `pack` task runs its `heimdall stage` subprocess and reports progress;
    - `Cancel` mid-compute kills the tools and sends `Cancelled`;
    - a spec whose identity differs from the plan's fails with cause `changed`.
- **Check:** `$T3 tests3/core/execution/test_worker.py`.
- **Files:** `framework3/core/execution/worker.py`, `point.py`, `wire.py`, `framework3/core/cli/stage.py`, `tests3/core/execution/test_worker.py`, `COPIED.toml`, `tests3/core/errand/added_keys.toml` (`[runs] kill_grace`).
- **Seam:** a real worker process, real sockets, a fixture point run for real.
- **Blocked by:** P5d, Q1, Q3.
- **Log:**
  - 2026-12-19, 3ebce67d (the Run's `configs/` read where the initiator writes it) and 1709ef42 (the worker). `worker.py`, `point.py` (today's execute and execute_prelim split at the commit, `split = true`), `wire.py`, `core/cli/stage.py` and `__main__.py`, `core/tools/quorum.py` copied, `schemas/defaults/runs.toml` started; capture keeps today's provenance record. `$T3 tests3/core/execution/test_worker.py`: 6 passed (the process test 37 s, today's run included); `tests3/test_copies.py tests3/core/logging tests3/core/execution` 175 passed; lint-imports 3 kept; old-tree diff empty. Decisions off the plan: Notes N1-N9.

### P5c · What a worker costs (S)

- **Acceptance:**
  - A worker's RSS is measured as a process and inline (a coroutine of its foreman) with P5b's point, then written into `core/logging/costs.py` beside round 61's numbers, with how it was measured.
  - The inline worker runs P5b's point to the same products.
  - No worker module imports matplotlib, yoda, pyarrow or textual. A test checks `sys.modules` after a worker's import and after its task.
- **Check:** `$T3 tests3/core/execution/test_worker_cost.py`.
- **Files:** `framework3/core/execution/worker.py`, `framework3/core/logging/costs.py`, `tests3/core/execution/test_worker_cost.py`.
- **Seam:** a real worker process.
- **Blocked by:** P5b.
- **Log:**
  - 2026-12-19, 4c0d3218: `costs.WORKER` measured (process 66.4 MB peak at its commit, inline 12.4 MB added; two runs each, within 0.2 MB) with how; `test_worker_cost.py` holds a fresh measure within ×2, the inline worker's products equal today's, no matplotlib, yoda, pyarrow or textual after import or task. The staff's helpers shared in `tests3/fake_foreman.py` (no conftest: a subprocess keeps its roots) and `tests3/staff.py`. Phase end: `$T3 tests3` 738 passed; lint-imports 3 kept; old-tree diff empty.

**Phase end:** `$T3 tests3` whole; `lint-imports`; `git diff --stat 8ad17371 -- framework tests recipes` empty.
