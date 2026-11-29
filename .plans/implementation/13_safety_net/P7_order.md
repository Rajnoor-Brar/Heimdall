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

## P7.2 A scratch root per worker (M)
- **Acceptance:**
  - `tests/conftest.py` derives `SCRATCH` per xdist worker, and the shadow Himinbjorg and the work's build per worker, built once and copied;
  - a run with no xdist is unchanged, and keeps the same paths;
  - the basetemp rule (`invariants.md`'s one pytest session at a time) is said again in the live doc for `-n`: one session, its workers inside it.
- **Files:** `tests/conftest.py`.
- **Check:** `python -m pytest -q tests/runner -m 'not slow'`, serial and unchanged; then P7.1's command, with fewer failures.
- **Blocked by:** P7.1.
- **Log:**

## P7.3 Each shared write made the test's own (M; may end blocked)
- **Acceptance:** each test of P7.1's list that still fails gets its own copy of what it writes (a `tmp_path` work, a copied fixture), its meaning kept. Then the fast suite passes under `-n 4`, twice.
- **If** a test's state cannot be made its own within the step, it is marked `@pytest.mark.serial` and run in the serial pass, not under `-n`. Each such mark is listed in the log, and all of them in `Implementation_Issues.md`. I-76 stays open for those.
- **Files:** found by P7.1.
- **Check:** `~/Himinbjorg/devtools/bin/python -m pytest -q tests/runner -m 'not slow' -n 4`, twice, then serially once.
- **Blocked by:** P7.2.
- **Log:**
