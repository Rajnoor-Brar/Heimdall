# P3 · The quorum, run directly

**Acceptance**
- **Merging:** `merge_ready` (`execute.py:231`) merges a point with a quorum once N of its shards are complete. It takes
  the first N complete in shard order, runs `merged_for(point, used)`, and is otherwise unchanged: the lock, `stale`,
  and the `_Merging` claim under `--rerun`. With no quorum it behaves exactly as before.
- **The record:** `merge.json` (`execute_prelim.merge_record`) and `provenance.json` record `used` and `spare` (each
  shard's tag) and `quorum`. The `append` count check runs over the used shards only.
- **The rest:** once the point is merged, its shards still running are stopped through their point's stopper
  (`run_points`, `execute.py:156-169`), and those not started are passed over. Each such attempt is kept with
  `cause = "spare"`. A `spare` result counts as neither failed nor stopped in `run_points`' counts.
- **Failure:** a shard's failure or stall fails its point only when fewer than N of its shards can still complete
  (complete + running + not started < N). Otherwise the point goes on.
- **A rerun of a complete point** is skipped as now. With `--rerun`, the set may differ, and the record says which.

**Files**
- `framework/runner/execute.py`: `merge_ready`, `run_points`, `_run_unit`.
- `framework/runner/execute_prelim.py`: `merge_record`.
- `framework/runner/quorum.py`, if `execute.py` would pass 800 lines.
- `docs/live/spare-shards.md`

**Check**
```
python -m pytest -q tests/runner/test_execute.py tests/runner/test_combine.py tests/runner/test_sizes.py
```
Seam: real processes (a fake generator script whose seed k ≥ N sleeps until killed: a real hang, not a flag), and
`run_points` on a 3 + 2 split.

Asserts:
- the point is complete with 3 shards merged;
- the sleepers are stopped, with cause `spare`;
- `merge.json` names both sets;
- with 3 failing shards out of 5, the point fails.

Blocked by: P2

## Log
- 2026-12-08: done; see 00_Plan.md Progress and Implementation_Notes.md.
