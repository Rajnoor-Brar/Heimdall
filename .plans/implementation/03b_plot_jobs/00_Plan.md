# Implementation round 03b: live blocks of a stage, and `heimdall plot` as a job

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-15, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 03](../../design_plans/03_plot_command/00_Plan.md), its phases P4–P5 ("round 03b" in its [Implementation](../../design_plans/03_plot_command/Implementation.md)), and design plan 12's P6 for a plot job (its configuration before it detaches; [12](../../design_plans/12_phases/00_Plan.md)). [Functional](../../design_plans/03_plot_command/Functional.md) §4–6 say what the user meets; not restated here. Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q2.3 + G2 | the words | state `running` → `live`, never shown; a live run's **stage** is `running`, `plotting` or `reporting`, shown and typed; `--state live` lists all three; a stage's blocks are **steps** (finalised 2026-11-14, Functional §6) |
| Q2.5 | `heimdall plot` on a terminal | a worker and a client, as `run` is (2026-11-13) |
| Q2.7 | the units | pages for stats; figures, then the typesetting pass, for the report (2026-11-13) |
| G4 | listing | a plot job is in the current list while it goes; finished ones are out of the history lists unless `--plots` (2026-11-14) |
| — | "the live list" | renamed "the current list" (2026-11-14) |
| 12 P6 | a plot job's two phases | it configures (loads and checks its document and sets, takes nothing yet) in the command typed, then detaches (2026-11-14) |
| A1 | approval of design plan 03 (this round's part) | yes (2026-11-14) |

**Assumptions that stand:**
1. No identity, seed or record format changes; `runs.VERSION` stays.
2. A Paint rebuild, if 4.2 needs a flush, is plot-only and safe (invariants); it is built alone, going light.
3. No work dir is written.

## Found while planning (verified at `e6c695a`)

- **`kind` is an existing field, not an unknown key.** `RunEntry.kind` defaults to `"run"` (`runs.py:101`), and `"cluster"` is its other value (`:201`). So the design's "`kind` goes to an older reader's `extra`" (Design P5, and design step 5.1) is wrong. An older checkout reads `kind = "plot"` as a field, and several of its paths test `kind == "run"`: `runs.paused` (`:603`), `cmd_watch`'s last ended run (`cli.py:2638`), and `runs.again`, which returns `[]` unless the argv starts `run` (`runs.py:613`), so its `--again` says "holds no heimdall run command". Only `stage` is new, and goes to `extra`. → 5.1 tests what the code at `e6c695a` does with such an entry (listing, `state_of`, `--again`, `watch`) in a `git worktree` of that commit under `forge/scratch/`, and writes the outcome in the live doc's **No longer holds** for older checkouts. The listing must not crash; an older `--again` refusing is acceptable and said.
- **`runs.again` accepts only `run`** (`runs.py:613`). → 5.3 lets it take a `plot` argv too.
- **A one-page Paint batch prints no JSON line that is read.** `_paint` parses lines only when `len(batch) > 1` (`plot.py:1598-1605`). → a single-page batch counts once when the process ends (R6).
- **`watch.State.apply` is at `watch.py:152`,** and an unknown `k` falls through every branch to `return []`. The implementer confirms it by a test before 4.1 relies on it.
- **The state word `"running"` is compared in 16 lines** of `runs.py`, `house.py` and `cli.py` (`grep -n '"running"' framework/runner/{runs,house,cli}.py`), of which `house.py:1085, 1095` are a point's status and stay. `watch.py` and `events.py` hold none.
- **Round 01 replaces `entry_of` and `running_at`.** This round's `watch N`, `stop N` and `--again` of a plot job use `run_ref`.
- **Round 03a's `cli.drawing(target)`** is the lock this round's worker holds while it draws.
- **Round 12's `configure()`** is what a plot job's configuration calls before it detaches (12 P6). If 12 has not landed, 5.3 is `blocked`.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts | rounds 01, 03a | XS |
| 4 | [Steps and their events](P4_steps.md) | a TTY shows a stage's section with a row a step; a pipe shows a block a stage; Paint counts while a batch runs | 0 | M, 4.1–4.3 |
| 5 | [The stage and the plot job](P5_plot_job.md) | `runs` shows `plotting`; `plot --detach` returns; `watch N` shows its blocks; `--state live` lists all three stages; live doc; full suite | 4, round 12 | M, 5.1–5.5 |

Frontier: in the order of the phase files. 5.1 needs nothing of phase 4 and may run first.

**Milestones.** ⏸ after 5.2 (the rename `running` → `live` has landed and the suite is green): report, then go on. It is the largest mechanical change, and the place a review would want to look.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/plot-command.md` (begun by 03a). Each step adds to it in its own commit. Stable pages need: `plot-stage`, `commands`, `live-runs`, `events`, the guide `watching.md`.
- **Mark the source** with ` · closed <step>` in the design file.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Fix inside the step's scope: fix it, note it.
- Outside it, or against a decision here: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The reporter | `runner/progress.py`, rank as `events.py` (so `plot.py` and `statstable.py` may import it; `tests/runner/test_imports.py` holds the ranks): `Reporter(bus=None, plain=False, prefix="")` with `say`, `step`, `count`, `end` (Design P4). With no bus it prints `say` lines and each `end` line, as today's `say` does | one object for in-process and worker |
| R2 | The event | `{"k": "step", "stage": <"plotting"\|"reporting">, "name": <step>, "state": "started"\|"counted"\|"ended", "done", "total", "unit", "extra": {...}, "line": ...}`; `doc:events` gains the line `step  state = started \| counted \| ended (stage, name, done, total, unit, extra, line)` | Design P4, with the stage named so a reducer opens the right section |
| R3 | The reducer | `State.apply` maps `step` onto a `_Point` (prefix `── <stage> · `, name the Run) and a `ToolState` a step, by Design P4; the stage's section never counts among the run's points; the Recorder ignores `step` for point counts | no second renderer |
| R4 | The run log | `started` and `ended` always; `counted` at most once a minute, by the rule the RunLog applies to a tool's progress | Design P4 |
| R5 | Paint's live read | `_paint` uses `Popen(stdout=PIPE, stderr=<a temporary file>)` and reads stdout line by line; each JSON line updates the outcome and calls `reporter.count("plot (root)", n)`; the failure log reads the temporary file as it read `done.stderr` | no pipe can block |
| R6 | A one-page batch | counted once, when its process ends | `_paint` reads no line for it (Found while planning) |
| R7 | A Paint flush | if 4.2's test shows the lines only at exit, `src/Apps/Paint/` gains `std::flush` (or `std::endl`) after each page's line, Paint is rebuilt alone (`taskset -c 0-5 nice -n 10 make -C <the Paint target>`, as `heimdall build --framework` names it), and the log says so | plot-only, safe |
| R8 | Sweeps on threads | each thread's reporter is plain and prefixes every line with its Run | lines rewritten in place by two threads interleave |
| R9 | The words | `runs.STATES` holds `live` for `running`; `runs.STAGES = ("running", "plotting", "reporting")`; `RunState.stage` (`entry.stage or "running"` when live, else `""`) and `RunState.shown` (the stage when live, else the state's text) | Functional §6 |
| R10 | The stage field | `runs.update(id, stage="plotting")` before a drawing, `"reporting"` before `make_report`, `stage=None` after; nothing without an entry | Design P5 |
| R11 | `--state` | `house.check_states` accepts `STATES` and `STAGES`; a stage matches `shown`, `live` matches the three stages | Functional §6 |
| R12 | Colours | `STATE_STYLE`: `running` `bright-cyan`, `plotting` and `reporting` `cyan`; the dict is keyed by the shown word | Functional §6 |
| R13 | The status line | only its first parts change: `shown`, then at `plotting` or `reporting` the latest step's `<step> <done>/<total>` (or its phase), from the entry's progress; `ongoing` only at `running` | Functional §6 |
| R14 | The rename of "live list" | the strings Design P5 lists, found again by `grep -rn 'live list\|live job\|live ones\|live runs' framework/runner/`; function names stay | Functional §6 |
| R15 | A plot job's worker | `cmd_plot` on a terminal (not `--plain`, not `HEIMDALL_DETACH=never`, not `--plan`): configuration first (12's `configure`, for a plot: the documents loaded, validated, `check_figures`, `check_texts`, and the lock tried and released), then `runs.spawn` with `--worker <id>` (suppressed in help), then followed as `cmd_run` follows its worker. `--detach` returns at once | 12 P6; Q2.5 |
| R16 | The plot job's entry | `kind = "plot"`, `stage = "plotting"`, `config = "<A>/<E>/<R>"` (or the across folder); written in configuration (12 P3) | Design P5 |
| R17 | Refused on a plot job | pause (`p`, the pause signal) and `--resume`: "a drawing has nothing to resume: heimdall runs --again N draws it again"; `--jobs`: "a drawing has no points" | Functional §5 |
| R18 | Stopped mid-drawing | the worker's SIGTERM handler ends after the current batch's bookkeeping; the end line names the sets whose folders were cleared and not completed, and the command that draws them | Design P5 |
| R19 | `--stats-only` on a terminal | a job, as a drawing is, with stage `plotting` | the design's log |

## Always / Never

- **Always:** one event stream for the terminal, `watch` and the run log; plain output off a terminal, with no escape code; a failed page prints its own line at once.
- **Never:** a new state word beyond the rename; a rise of `runs.VERSION`; a point's own status `running` renamed; a function renamed for the "current list" rename.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | (log only) |
| 4.1 | done | c042c8e |
| 4.2 | done | 507f497 |
| 4.3 | done | 7ec216b |
| 5.1 | done | 0c65713 |
| 5.2 | done | 449f5d9 |
| 5.3 | done | 82d8f0d |
| 5.4 | done | 743e0c1 |
| 5.5 | done | (this commit) |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §4 | the live view of a stage | 4.1 |
| Functional §4 | the plain block a stage | 4.1 |
| Functional §4 | Paint's live count | 4.2 |
| Functional §4 | the report's and mpl's counts; the pass | 4.3 |
| Functional §4 | a sweep's sections named by Run | 4.1 (R8) |
| Functional §5 | a drawing as a job; `d`, `watch`, `stop`, `--again`, `--forget`; refusals; `--plain` in-process | 5.4 |
| Functional §5 | an older checkout lists it | 5.1 (corrected: `kind` is a field) |
| Functional §6 | `live`, stages, steps; shown; typed; colours; status line | 5.2 |
| Functional §6 | the current list; `--plots` | 5.3 |
| Design P5 | the stage on a run's entry | 5.2 (R10) |
| 12 P6 | a plot job configured before it detaches | 5.4 (R15) |
| Implementation § round end | fast and slow suites | 5.5 |
