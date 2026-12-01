# Round 36: runs control (force jobs, clean, the grand queue)

Stage 3. Written 2026-12-01 from [design plan 17](../../design_plans/17_runs_control/00_Plan.md) (approved 2026-12-01), against `5dded0b`. Built in the same session, on the developer's order ("okay to all, implement"); ordered ahead of rounds 25–35. No step pauses.

## The gate

Every recommendation of design 17's gate 2:
- Q1: a point's progress is its tools' largest `done/total`, and 0 for a point still in its prepare step or with no total.
- Q2: `heimdall runs --jobs JOB M --force`; at `runs -i`, `j` then `M!`.
- Q3: `--clean` removes ended chains older than 1 day; `--older DAYS` changes that, and `--all` means any age.
- Q4: removal is final, and the plan names the `--again` commands it ends.
- Q5: `heimdall run CFG --queue` joins the grand queue; `heimdall runs --queue-slots K` sets its slots (default 1).
- Q6: a slot counts only the grand queue's own running jobs.
- Q7: `heimdall runs --merge Q1 Q2` appends Q1's waiting runs after Q2's last.
- Q8: K lives in `runs/grand.json`.
- P1's two open points: a forced point escalates as a stop does; only `run_points`' points are shed.
- P3's two open points: a chain can sit behind a grand member, outside the slot count; a sweep with `--queue` joins as one chain whose head is a grand member.

## Found while planning (at `5dded0b`)

- **A per-point stop needs no new signal path.** Every point-side reader of the stopper only reads `requested`, `hard`, `halted` and `pausing` (`execute.py`, `record.py:399`; grep: the one write is `session.py:140`). So a per-point proxy that adds its own `shed` to `requested`/`halted` stops one point through the existing ladder (`run_group`'s SIGINT, then GRACE, TERM_GRACE).
- **Progress is already in the worker.** Each running tool has a `ToolState` with `done` and `total` (`status.py:89`), made in `run_group` (`execute.py:311`). A bus subscriber is not needed: `run_group` hands each state to the stopper (`track`).
- **The recorder and tallies ignore a point state they don't list** (`runs_recorder.py:151`, `:207`). A `requeued` point event therefore counts as neither ended nor stopped. The watch's reducer needs a branch for it.
- **The grand queue fits `queue_of`** (`runs.py:701`) once members with `queue == "grand"` are ordered by `joined`. The listing's `queue X k of n` then works unchanged.
- **`prune`** (`runs.py:471`) removes an entry's four files inline. `--clean` shares that remover.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_force.md) | per-point stop, progress, `--jobs … --force`, requeue | its tests: real processes | — | M |
| [P2](P2_clean.md) | `runs --clean` and its filters | its tests | — | M |
| [P3](P3_grand.md) | grand queue: `--queue`, slots, `--queue-slots`, `--merge`, the listing | its tests: real waiter processes | — | L |

At each phase's end, `tests/runner -m 'not slow'` runs. At the round's end, the fast suite runs, then the slow suite.

## How a step is done

Read the code at the line given; write the test that fails on the old code; build; run the step's check; update the live doc (`docs/live/runs-controls.md`) in the same commit; one commit a phase, staged by path.

**Stop rule:** a check failing outside the step's scope gets an entry in `Implementation_Issues.md`, the step is marked `blocked`, and the work goes on.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| requeue's event | a `point` event, `state: "requeued"` | no new kind in `events.KINDS`; the recorder ignores it by construction |
| requeue's attempt | verdict `stopped`, cause `requeued` | `attempts.jsonl` keeps it, and `log` shows it |
| grand ask to a waiter | a new ask `join` (`at=`), and `first` for `--prioritise` | an entry has one writer (its worker) |

## Always / Never

As [design 17](../../design_plans/17_runs_control/00_Plan.md)'s. And: never kill a point's tools outside the ladder.

## The ledger

| Source item | Home |
|---|---|
| design 17 P1 (force jobs) | P1 |
| design 17 P2 (clean) | P2 |
| design 17 P3 (grand queue) | P3 |

## Progress

- 2026-12-01: written; P1 started.
- 2026-12-01: P1, P2 and P3 built, each by its named checks (test_force_jobs 6, test_grand 14, test_runs' clean tests; test_runs, queue, live, complete, parallel, attempts, status, key_spelling green).
- 2026-12-01: fast suite: 15 failed, 3627 passed. Four were this round's (test_flags, test_imports, test_one_cli, test_sizes) and are fixed (see Implementation_Notes); the other 11 follow the developer's uncommitted palette and style edits (`framework/plot/palettes.toml`, `framework/plot/style/base.toml`), not this round. Rerun after the fixes: 11 failed, 3631 passed; the 11 all follow those palette and style edits (test_palettes 4, test_mpl_drawing 3, test_plot 1, test_docs' generated pages (style, keys) and editor schema (grid, gap defaults); `stopping.py`'s row first put runner.md over its cap, then folded into execute's row).
- 2026-12-01: committed e2e6d18 (code, tests, live doc, generated pages, runner.md's row) and 45b5429 (plans). The three phases share files and one live doc, so they are one code commit. Waiting for review by another session; the slow suite runs at round 37's end.
