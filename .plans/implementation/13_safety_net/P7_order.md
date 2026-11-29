# P7: tests independent of their order (I-76)

Fog at its pickup. The approach is set here, and the fixes are found by P7.1.

Live doc: `docs/live/suites.md` (P5's), gaining `-n`.

## Always / Never for this phase
- **Always:**
  - a writing test gets its own copy of what it writes;
  - an xdist worker gets its own scratch root: `forge/scratch/` + `xdist-<worker id>`, through the same `HEIMDALL_*` variables `conftest` sets, made from the worker id (`PYTEST_XDIST_WORKER`);
  - `-n` at most 4, under `taskset -c 0-5`.
- **Never:**
  - a test made to pass by sleeping, retrying or deselecting;
  - a fixture changed without the test that needs it;
  - the session's `make all` run more than once a session's worker. If each worker would build, a build made once is copied to each worker's root instead.

## P7.1 The list (S)
- **Acceptance:**
  - run `~/Himinbjorg/devtools/bin/python -m pytest -q tests/runner -m 'not slow' -n 4`, twice;
  - run each test that failed again alone, serially, to confirm it passes alone, since a test failing alone is not this phase's;
  - write the failing tests in the log, each with the state it shares: a file under the scratch work, a record, the registry, an environment variable or a module cache.
- **Check:** the log's list.
- **Blocked by:** P6.1.
- **Log:**
  - 2026-11-29: `-n 4` on `tests/runner -m 'not slow'`: run 1, 17 failed, 2960 passed; run 2, 32 failed, 2945 passed. That is 39 tests in all, 10 of them in both runs. All 39 pass alone, serially, in one session: 39 passed. The state all of them share is the scratch root, `forge/scratch/`, one for every worker:
    - **the registry** (`HEIMDALL_RUNS`, emptied by `an_empty_registry` before each test): `test_queue` (6), `test_pause` (6), `test_live` (6), `test_complete` (2), `test_cluster` (5), `test_runs` (3, among them the recorder's timing);
    - **records and the library** (`HEIMDALL_RECORDS`, `HEIMDALL_RESULTS`): `test_library` (9), `test_run_marks` (1);
    - **both, the registry and the record trees:** `test_snapshot`'s disk-floor test (1): another worker's entry and records appeared between its two looks.

## P7.2 A scratch root per worker (M)
- **Acceptance:**
  - `tests/conftest.py` derives `SCRATCH` per xdist worker, and the shadow Himinbjorg and the work's build per worker, built once and copied;
  - a run with no xdist is unchanged, and keeps the same paths;
  - the basetemp rule (`invariants.md`'s one pytest session at a time) is said again in the live doc for `-n`: one session, its workers inside it.
- **Files:** `tests/conftest.py`.
- **Check:** `python -m pytest -q tests/runner -m 'not slow'`, serial and unchanged; then P7.1's command, with fewer failures.
- **Blocked by:** P7.1.
- **Log:**
  - 2026-11-29, `722eda2`. `conftest` derives `SCRATCH` from `PYTEST_XDIST_WORKER` as `forge/scratch/xdist-<id>`; the shadow and every `HEIMDALL_*` root follow it. xdist's controller makes the work once, in `pytest_configure`, and writes `forge/scratch/work-made.json`. Each worker reads that file into a `CompletedProcess`, the real type, and copies `work/build` into its own work. `HEIMDALL_TESTS_LIVE_MACHINE` keeps the real root, since workers inherit the shadow's `HEIMDALL_MACHINE`. `support.WORK` reads `HEIMDALL_WORK`. The new `test_scratch.py` failed under `-n 2` on the old code (`forge/scratch != forge/scratch/xdist-gw0`). Check: serial, 2977 passed, 3 skipped (paths unchanged); `-n 4` twice, 1 failed each (`test_shadow_root`).

## P7.3 Each shared write made the test's own (M; may end blocked)
- **Acceptance:** each test of P7.1's list that still fails gets its own copy of what it writes (a `tmp_path` work, a copied fixture), its meaning kept. Then the fast suite passes under `-n 4`, twice.
- **If** a test's state cannot be made its own within the step, it is marked `@pytest.mark.serial` and run in the serial pass, not under `-n`. Each such mark is listed in the log, and all of them in `Implementation_Issues.md`. I-76 stays open for those.
- **Files:** found by P7.1.
- **Check:** `~/Himinbjorg/devtools/bin/python -m pytest -q tests/runner -m 'not slow' -n 4`, twice, then serially once.
- **Blocked by:** P7.2.
- **Log:**
  - 2026-11-29, `fa8277c`. `test_shadow_root` pinned the shadow's parent's name, `scratch`; it now reads the root as the session's `SHADOW`, inside `forge/scratch`, with the same meaning in a serial run. No `serial` mark was needed. Check: `-n 4` twice, 2978 passed, 2 skipped each, about 50 s against 140 s serial; serial once, 2978 passed, 2 skipped.
