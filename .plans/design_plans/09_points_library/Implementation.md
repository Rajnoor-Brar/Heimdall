# 09 · Implementation method

One round. One concern a commit, the test failing first. Live doc: `docs/live/library-default.md`, affecting `identity` (no: the key is unchanged), `outputs`, `housekeeping`, `settings-errand`. It is listed under `affects` only for the pages whose claims change.

### Step 1.1 · `library.own_folder` and the rule in `_planned_points` (S)
- **Acceptance:** a fixture Run with its own point folders, with `library = true`, plans its points as its own, runs (skipping the complete ones) and draws as before, and prints the one line. No file moves.
- **Files:** `framework/runner/library.py` (`own_folder`, beside `linked` at `:76`); `framework/runner/cli.py` (`_planned_points` at `:503`, the run's start near `:1544`).
- **Test seam:** `tests/integration/test_library_share.py` (real Runs, real links).
- **Check:** `pytest tests/integration/test_library_share.py tests/runner/test_library.py -q`
- **Blocked by:** none.

### Step 2.1 · The default flipped; fixtures pinned where they assert folders (S–M)
- **Acceptance:** a new fixture errand pools with no `library` key; every other test passes, with `library = false` added only to the fixture configs whose tests assert a folder's shape.
- **Files:** `framework/schema/run.toml` (`:166-172`); `tests/fixtures/work/configs/**` (named in the commit); regenerated `docs/reference/`.
- **Check:** `pytest -q` (fast suite), then the slow suite alone.
- **Blocked by:** 1.1.

### Step 3.1 · The `--rerun` notice (S)
- **Acceptance:** `--rerun --plan` and the run's start name the other Runs linking each replaced entry.
- **Files:** `cli.py` (the plan's listing; the run's start); `library.py` (`links`, reused).
- **Test seam:** `tests/integration/test_library_share.py`.
- **Check:** `pytest tests/integration/test_library_share.py -q -k rerun`
- **Blocked by:** 2.1.

### Step 3.2 · The cluster's line (XS)
- **Acceptance:** `heimdall cluster --dry-run` of a pooling config prints the line once.
- **Files:** `framework/runner/cluster.py`.
- **Test seam:** `tests/runner/test_cluster.py`.
- **Check:** `pytest tests/runner/test_cluster.py -q -k library`
- **Blocked by:** 2.1.
