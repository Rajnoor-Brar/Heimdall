# 17 Runs control

Stage 2 of [work](../../../docs/rules/work.md). Source: the developer's request of 2026-12-01 (eight items, then a ninth mid-session). Status: **approved 2026-12-01** (gate 2: every recommendation, "okay to all, implement"). Round: [36](../../implementation/36_runs_control/00_Plan.md).

## The request, and where each item went

| # | Asked | Size | Where |
|---|---|---|---|
| 1 | `--queued-to` when resuming or running again via `runs` | S | built: `runs --resume/--again JOB --queued-to JOB2 [--priority]` ([live doc](../../../docs/live/runs-controls.md)) |
| 2 | pause from `heimdall runs -i N` | S | built: `p` at `-i` for a running job, and `runs --pause JOB` |
| 3 | `runs N` without `-i`, as `watch N` | S | built: positional JOB = `-i JOB` (gate 1: answer a) |
| 4 | force the job count down, stopping the points with least progress | M | [P1](P1_force_jobs.md) |
| 5 | `runs --clean`, with flags for what goes | M | [P2](P2_clean.md) |
| 6 | `heimdall runs` also shows what ended in the last 8 hours | S | built: `ended in the last 8 hours` after the current list |
| 7 | a grand FIFO queue | L | [P3](P3_grand_queue.md) |
| 8 | more flags to rivet | S | built: `[tools.<rivet>] flags` ([live doc](../../../docs/live/rivet-flags.md)) |
| 9 | a rough ETA in the live watch's summary line | S | built: `~<t> left` ([live doc](../../../docs/live/watch-eta.md)) |

The small items skipped stages 2–3 (work.md allows it for small work). Each was built with its tests and live doc, and none is run in the suite yet (see Progress).

## Gate 1 (2026-12-01): the answers

- **`runs N`**: `heimdall runs N` is `runs -i N`. Not a self-refreshing listing.
- **Grand queue**: a *separate, opt-in* queue (`--queue`), beside the per-run queues. Queues can be **merged** (one appended to another). The grand queue may be special, with abilities standard queues lack, such as **several live jobs at once**. Its details go to gate 2 (P3).
- **`--clean`**: whole ended chains only (never a live, queued, held or paused attempt), with their logs and ask/control files, filtered by age and state. `--plan` comes first, then a typed word. `records/` is never touched.
- **Force jobs**: the stopped points go **back to the run's todo** and are rerun from scratch later, so the run still completes every point.

## Gate 2: open, each with a recommendation

Assumptions stand beside the questions. Correct any that are wrong.

**P1, force jobs**
1. *Progress measure.* Recommended: the fraction of a point's events done (its counting tool's `done/total`, as the watch's ETA reads it), with a point still in its prepare step or `init` counting 0. Alternative: wall time run.
2. *Spelling.* Recommended: `heimdall runs --jobs JOB M --force` and, at `runs -i`, `j` then `M!`. Alternative: a separate `--jobs-now`.

**P2, clean**
3. *Default age.* Entries already leave after 30 days (`runs.KEEP_DAYS`, `runs.prune`, `runs.py:44`, `:471`). Recommended: `--clean` alone removes ended chains older than **1 day**, `--older DAYS` changes it, and `--all` means any age. Alternative: no default, so an age is required.
4. *The history lists after a clean.* `--again` needs the entry. Recommended: removing an entry is final, and the plan says which `--again` commands it ends.

**P3, grand queue**
5. *Spelling.* Recommended: `heimdall run CFG --queue` (no value) joins the grand queue; `heimdall runs --queue-slots K` sets how many of its jobs run at once (default 1). Alternative: `--queued-to grand`.
6. *What "a free slot" counts.* Recommended: only the grand queue's own running jobs (it is a pool of K). Alternative: every running job of yours on the machine (a machine-wide cap).
7. *Merge.* Recommended: `heimdall runs --merge Q1 Q2` appends queue Q1's waiting runs after Q2's last, in order, by `behind` asks under the queue lock. Q2 may be the grand queue. Q1's running head is not moved. This is I-143's "move between queues", made whole-queue.
8. *Where K lives.* Recommended: in the grand queue's own file, `runs/grand.json` (one writer: the command, under the queue lock), not `machine.toml` (live state never rewritten).

## Always / Never

- Always: one writer per entry; every ask is written under `runs.queue_lock()`; a refusal leaves nothing configured.
- Never: delete a live, queued, held or paused entry; touch `records/`; signal a worker of another PID namespace.

## Decision log

- 2026-12-01: items 1–3, 6, 8 and 9 built without a round (small work). Gate 1 answered as above.
- 2026-12-01: gate 2 answered with every recommendation (Q1–Q8, and the two not-yet-specified points of P1 and P3 as recommended); the developer ordered the build.

## Progress

- [x] Small items built, with tests and live docs (`runs-controls`, `watch-eta`, `rivet-flags`).
- [x] Their tests run, 2026-12-01 ~17:55, alone: `tests/runner -m 'not slow'` 3520 passed, 3 skipped. Six older tests changed with the behaviour (the 8-hour section, the `p pause` key) and completion kinds were added for the new arguments. An earlier targeted rivet run (13 passed) overlapped another session's slow suite (1 failed, 123 passed: a font-fallback warning in `test_process_generators_p4`, not in these files).
- [x] Gate 2 answered 2026-12-01: every recommendation.
- [x] Round 36 written for P1–P3.
