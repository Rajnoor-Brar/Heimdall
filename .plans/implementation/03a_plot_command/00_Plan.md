# Implementation round 03a: `plot --no-stats`, one drawing at a time, `[plot] make_report`

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-14, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 03](../../design_plans/03_plot_command/00_Plan.md), its phases P1–P3 ("round 03a" in its [Implementation](../../design_plans/03_plot_command/Implementation.md)). Its P4–P5 are [round 03b](../03b_plot_jobs/00_Plan.md). [Functional](../../design_plans/03_plot_command/Functional.md) §1–3 say what the user meets, and this round does not restate them. Where this file and a design file disagree, this file is the later decision, and [Found while planning](#found-while-planning-verified-at-e6c695a) says why.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q2.1 | the report switch | `[plot] make_report = true`, a plot key in no identity, carried by `--style-sync`; no flag (2026-11-13) |
| Q2.2 | its chain | `[errand] plot` decides whether a run draws, `make_report` whether the drawing ends in a report; `--no-plot` means no report (2026-11-13) |
| G10 | two drawings of one Run | the second is refused, naming the first (2026-11-14) |
| A1 | approval of design plan 03 (this round's part) | yes (2026-11-14) |
| A2 | metric figures under `--no-stats` | yes (2026-11-14): they are not drawn, and one line names them as kept (Found while planning, first item) |

**Assumptions that stand:**
1. No identity changes: `[plot]` is outside every identity (checked by `tests/runner/test_identity_golden.py` in 3.1's check).
2. No binary is rebuilt in this round.
3. No work dir is written; tests draw into `forge/scratch/`.

## Found while planning (verified at `e6c695a`)

- **Metric figures are written under `statistics/`.** `metric_pages` draws into `page.numbers / "figures"`, that is `statistics/<set>/figures/` (`plot.py:1163`), and they are built from Paint's per-page numbers (`statistics_of(page)`, `:1142`), not from `statistics.csv`. Today they are drawn only when the drawing measures (`_draw_stage`, `plot.py:1701-1702`). So Functional §1's "a `metric` figure is drawn from the CSV on disk" contradicts its own "`statistics/<set>/` is left byte for byte". → **A2**. If the developer says yes, design step 1.2 goes, and `--no-stats` leaves metric figures as they were, saying so. If no, 1.2 is rebuilt as "drawn, and `statistics/<set>/figures/` alone may change", and the byte-for-byte check excludes that folder.
- **`heimdall plot` does not go through `draw_run`.** `cmd_plot` calls `plot.draw(doc, configuration, members, print)` itself (`cli.py:1900`); `style_sync --replot` does too (`:1957`), and so do the two `--across` style-sync paths (`:2042`, `:2060`); `--stats-only` calls `plot.measure` through `cmd_stats` (`:1984`). Only a run's plot stage uses `draw_run` (`cli.py:583`, its calls at `:597-598`). So a lock "around the body of `draw_run`" would miss five of the six drawing sites. → R2: one helper, `cli.drawing(target)`, wraps all four.
- **The lock cannot sit inside `plot.draw`:** `plot._draw_stage` calls `plot.measure` when `[stats]` is a pass of its own (`plot.py:1699-1700`), and a second `flock` on a new file descriptor in the same process would refuse itself. → R2 takes it once, in the command.
- **`--no-stats` already exists on `heimdall run`** (`cli.py:89`, read at `:1744`). The plot parser's `--stats-only` is at `:124`. `--no-stats` is added to the plot parser beside it, with the same `dest`.
- **`plot.draw` already measures only when asked** (C1 of the index holds): `_draw(..., table=bool(stats) and not separate)` (`plot.py:1698`); `_tables` clears `statistics/<set>/` only when `table` (`:2037`, `:1906`).
- **The report's entry** is `report.planned(first, rest, output)` then `report.build(plan)` (`cli.py:1845-1851`; `report.py:2419`). `make_report` calls the same two with the Run's folder as the one source.
- **`[plot]`'s schema keys** run from `framework/schema/run.toml:690` (`[plot.backend]`) to `:1030` (`[plot.figures]`). `make_report` goes after `[plot.legend_metric]` (`:965`), with the other switches.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; an integration test with Paint is run alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts | none | XS |
| 1 | [`--no-stats`](P1_no_stats.md) | `statistics/` byte for byte after `plot --no-stats`; the age line | 0 | XS, 1.1 |
| 2 | [The lock](P2_lock.md) | a second drawing of one Run is refused while the first draws, by each of the six call sites | 0 | S, 2.1 |
| 3 | [`make_report`](P3_make_report.md) | Functional §3's rows that need no 08 hold; live doc; full suite | 2 | S, 3.1–3.2 |

Frontier: 1.1 and 2.1 are independent, but both edit `cli.py`: one at a time, in order.

**Milestones.** None mid-round. The round ends at 3.2.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/plot-command.md`, begun at 1.1 (Now holds · No longer holds · Decisions · Stable pages need: `plot-stage`, `commands`, `live-runs`). Each step adds to it in its own commit. Round 03b continues the same page.
- **Mark the source** with ` · closed <step>` in the design file, same commit.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), open findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Fix inside the step's scope: fix it, note it.
- Outside it, or against a decision here: an Implementation_Issues entry (what failed, the output, what it blocks), the step `blocked`, go on with what it does not block.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | `--no-stats` with the other options | refused with `--stats-only` ("--no-stats and --stats-only ask for opposite things"); allowed with `--plan` (nothing measured either way), `--across`, `--sets`, `--style-sync --replot` | Functional §1 |
| R2 | Where the lock lives | `cli.drawing(target: Path)`, a context manager on `target.parent / ".drawing.lock"`; wrapping every `plot.draw` and `plot.measure` call of `cli.py` (`:597-598`, `:1900`, `:1957`, `:1984`, `:2042`, `:2060`; `grep -n 'plot.draw(\|plot.measure(' framework/runner/cli.py` lists them), and `make_report` with them. For `--across`, `target` is the across document, so the lock is the across folder's | six sites; one lock a process |
| R3 | What the lock file holds | one JSON line, `{"pid": <pid>, "run": <$HEIMDALL_RUN_ID or null>, "since": <epoch>}`, written after `flock(LOCK_EX \| LOCK_NB)` succeeds; left on disk after release (the kernel's lock is the truth, the file only names the last holder) | a refusal names the holder; no stale-lock cleanup |
| R4 | The refusal | `HeimdallError("results/<A>/<E>/<R> is being drawn by [N] (pid P)", hint="heimdall watch N follows it")`, `[N]` from `house.live_entries` when the pid is a worker's; else `by pid P` and the hint `heimdall stop --pid P`. Until 01 lands, the hint says `watch -i N` | G10 |
| R5 | `--plan` and `rank` | take no lock | they write nothing |
| R6 | The age line | after a drawing with `--no-stats`, one line a set: `stats: <set>: kept as measured <YYYY-MM-DD HH:MM> (--no-stats)` from `statistics/<set>/statistics.csv`'s mtime, or `stats: <set>: none measured yet`. One set: the set's name is left out | Functional §1 |
| R7 | Where `make_report` runs | `cli.report_after(doc, target, say, *, narrowed, failed)`, called inside `drawing(target)` after the drawing, by `cmd_plot` and `draw_run`; not by `cmd_stats`, `--plan`, or `style_sync` without `--replot` | Functional §3 |
| R8 | "Narrowed" | `args.draw_sets`, `args.points` or `args.page_points` set, or a run's `--points`; the skip line names the first that is | Functional §3 |
| R9 | A failed report | its `HeimdallError` or exception is printed as `report: failed: <message>`; the command's exit is 1; the drawing's pages stay; a run's points' verdicts are unchanged | Functional §3 |
| R10 | 08's row ("no report recipe") | not built here: 08 adds it when `presets = false` exists | the row needs 08 |

## Always / Never

- **Always:** `statistics/` left byte for byte by a drawing that does not measure; the lock taken once, in the command, around the drawing and its report.
- **Never:** a lock taken by `--plan` or `rank`; `make_report` in an identity; a new flag for the report.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | (log only) |
| 1.1 | done | c086fa2 |
| 2.1 | done | cfd4c93 |
| 3.1 | done | a6621b8 |
| 3.2 | done | (this commit) |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | `--no-stats`; byte for byte; the age line; refused with `--stats-only`; not a preference | 1.1 |
| Functional §1 | `legend_metric` still shown | 1.1 (Paint's ranges pass, unchanged; a test asserts the legend) |
| Functional §1 | a `metric` figure from the CSV | A2: not drawn; design step 1.2 dropped (Postponed) |
| Functional §2 | one drawing a Run; `--plan` and `rank` free; no stale lock | 2.1 |
| Functional §3 | every row but the last | 3.1 |
| Functional §3 | "no report recipe" | 08 (R10) |
| Design § Overlaps | I-87 (flock on Lustre) | the live doc's sentence, 2.1 |
| Implementation § round end | fast and slow suites | 3.2 |
