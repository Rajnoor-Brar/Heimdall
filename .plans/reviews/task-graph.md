# Review of `task-graph`: handoff, 2026-12-24

`task-graph` (design 36 and I-339 to I-350, 27 commits, tip `63623dd8`) was merged into `main` on 2026-12-24, a fast-forward, on the developer's order. **The review is not finished, and the round is not closed:** the suites were stopped, and one regression is open. Nothing is pushed.

## Open: an archive with a Run's plugin folder cannot be reinstated

- **Until it is fixed, do not run `heimdall library archive`** on an assignment that has Runs made by this code with the work dir's own Rivet plugins. The archive is written and the Runs are cleared; `heimdall library reinstate` then refuses it. The files are still in the `.tar.gz`.
- **Cause:** `2658e9b2` (I-349) makes `records/<AER>/run/plugins/<key>/`, links to the work dir's `build/Rivet/` (`loads`, in `framework/core/execution/point.py`). `members`, in `framework/utilities/archive/archive.py`, refuses any link that leaves the assignment's folders.
- **Seen in:** `tests/core/cli/test_readers_b.py::test_an_archive_reinstated_in_another_work_dir_reads_as_before`, which fails with `DecayRiv.info … leaves records/Demo: refused`.
- **A likely fix, not tried:** `run/plugins/` stays home, by `home.stays_home`, which `_skip` in `archive.py` asks. A launch makes the folder again when it is missing. Look at what else asks `stays_home`, and at archives already made with such links.

## Open: a test that fails when two launches share a second

`tests/core/cli/test_needs.py::test_a_chain_goes_in_the_order_needs_ask_for` failed once. The order was right (`c`, `a`, `b` in its output), but `begun()` sorts by `attempts.jsonl`'s `at`, which is in whole seconds, and `a` and `b` had the same one. The test needs another measure of order; the code does not change.

## What was reviewed

By a session that built none of it. All of `framework/`'s diff was read; the tests' and the generated docs' diffs only in part.

| Looked at | Result |
|---|---|
| Stops, cancelled jobs | One defect, fixed in `63623dd8`: during a stop, a foreman's job that Slurm had started and that had not joined got a `scancel` and an `sacct` each turn, 60 of each in 60 turns. Its new test fails on the old code |
| A stop while workers start (0, 0.3 and 0.8 s after the overseer's endpoint) | Each ended in 4 to 6 s; the relaunch finished, and no sample was made twice |
| Two Runs launched together, sharing all 6 library shards | 6 made, both Runs done, both merges right |
| `work.db`, schema 2 to 3 | Copies of the 20 real ones upgraded with every row kept, 0.06 s at most. The upgraded fixture has the shape of a new file |

Those scenarios ran directly on this PC. Nothing ran on a real cluster in this review.

Two suspicions from reading, not proven, and thought older than the branch: a Drain that arrives as an Assign is queued may leave a stale empty reply in a worker; if f00 cannot start a worker's process, the overseer goes on without it.

## Tests

| Suite | At | Result |
|---|---|---|
| Fast | `8a62ce3b` | **Stopped at 42 %**: 2,755 passed, 2 failed (both above), 6 skipped, 1 expected failure |
| `tests/core/execution/test_retire.py` | `63623dd8` | 40 passed |
| Slow | | **Not run** |

The fast suite's log: `~/Himinbjorg/forge/scratch/task_graph_wt-review-fast.log`.

## To do, in order

1. Fix the archive regression, then the test.
2. Run the fast suite whole, then the slow suite alone, on that commit ([testing](../../docs/stable/internals/testing.md)).
3. Close, by [work](../../docs/rules/work.md)'s stage 5:
   - an entry in [Notes](../Notes.md) § Rounds, and V763 to V769 under its "Off-plan decisions awaiting your yes" where they are not the developer's own words;
   - design 36 leaves: its folder and its line in the [index](../design_plans/00_Index.md), which still says it is not merged. Its S2 (one step shared by several points) and S3 (a tool over some of the points) are written nowhere else: keep them in the [bucket list](../Bucket_List.md) first;
   - the empty section "From the developer's test Runs" leaves [Issues](../Issues.md);
   - this file leaves.
4. The developer's to decide: pushing; the worktree `~/Himinbjorg/forge/scratch/task_graph_wt` and the branch `task-graph`, both still there; the branch `task-order-parked`.
