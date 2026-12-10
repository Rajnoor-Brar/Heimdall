# P4 · The quorum on Slurm

**Acceptance**
- **A worker** (`heimdall run … --stages points` under Slurm) passes over a shard whose merged point is complete.
- **While a shard runs,** its supervision loop (`execute.py:386-430`) checks the merged point's `.complete` between
  polls, at most every 30 s. When it appears, the worker stops that shard with cause `spare`: through the same path as
  a stop, its process group sent SIGTERM, then SIGKILL.
- **The worker that completes the N-th shard merges the point**, as the last shard's worker does now.
- **The finish job's `merge_left`** (`execute.py:247`) merges a point whose quorum is met and which nobody merged.
- **The submission's units** (`cluster.py:461-522`) are all N + K shards; the progress line counts events against N's.

**Files**
- `framework/runner/execute.py`
- `framework/runner/cluster.py`
- `framework/runner/quorum.py`
- `docs/live/spare-shards.md`

**Check**
```
python -m pytest -q tests/runner/test_cluster.py tests/runner/test_slurm_views.py tests/runner/test_execute.py
```
Seam: two worker processes on a 2 + 1 split, through the test's fake Slurm (`tests/runner`'s, real types).

Asserts:
- the second worker's spare is stopped within one poll of the merge;
- the finish job merges a quorum left unmerged.

Blocked by: P3

## Log
- 2026-12-08: done; see 00_Plan.md Progress and Implementation_Notes.md.
