# P4 · Shards run, merged by whoever ends the last (design 22 P4, X4)

[22 P4](../../design_plans/22_shards/P4_running.md) holds the records and results layout and the count checks.

**P4.1 The shard as the unit** (M).
- `run_points` takes the plan's shards, not its points. Round 45's `demand` counts them, as do `parallelism` and the live `--jobs` cap.
- Each shard has its own `PointLock`, `.complete`, attempts and history.
- Round 45's K1 re-check holds per shard.
- Check: `python -m pytest -q tests/runner/test_shards_run.py -k unit tests/runner/test_parallel.py`.

**P4.2 Merging by whoever ends the last** (M, X4).
- After a shard completes, the thread checks its point. If every shard is complete and the point is not, it takes the point's lock with `wait=False`:
  - held by another: it moves on;
  - had: it merges level by level, runs what runs once, writes `merge.json` and the point's `.complete`.
- The count check:
  - `append`: the merged count equals the sum of the inputs';
  - `stack`: each component's count is recorded.
- A merge that fails leaves the shards complete; the next run merges again.
- The same function serves a worker (P5) and the finish job's sweep of points left unmerged (`merge_left(plans)`).
- Check: `python -m pytest -q tests/runner/test_shards_run.py -k merge`.

**P4.3 Resume, rerun, records** (S).
- A failed shard reruns alone, and a stop resumes.
- `--rerun` reruns a point's shards (their library entries replaced) and merges.
- `records/…/points/<point>/` holds `merge.json` and `shards/<tag>/`, linked to library entries; `results/…/points/<point>/` likewise.
- Check: `python -m pytest -q tests/runner/test_shards_run.py tests/runner/test_combine.py tests/runner/test_library.py tests/runner/test_lifecycle.py`.

Files: `execute.py`, `record.py`, `library.py`, `post.py` (the combined stage left only for old Runs), `tests/runner/test_shards_run.py` (new). Seam: `run_points` with fake chains of the fixtures' real types. Blocked by: P3.

Log:
- 2026-12-06 P4 done: shards as units in `run_points`, the merge by the thread that ends a point's last shard (`merge_ready`, under the lock; once a run under `--rerun`), `merge_left`, `merge.json` and the append count check (`execute_prelim.merge_record`, `hepfiles.xsec`), a failed shard rerun alone, a rerun, the library links of shards (`library._point_links`), the view's shard heading (V574). Fixed on the way (Notes): `{partial:output}` of an intermediate, `merges/` made, the library's scan. Check: test_shards_run (8, failing at 98d7866: no shards run), test_combine, test_library, test_lifecycle, test_parallel, the view's and argv's tests: 332 passed; test_imports, test_sizes.
