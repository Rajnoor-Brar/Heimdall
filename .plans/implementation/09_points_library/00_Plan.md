# Implementation round 09: the points library on by default

Status: planned 2026-11-14 against the code at `e6c695a`. Not started: it runs on the developer's order, before round 11a, which needs its step 1.1.

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 09](../../design_plans/09_points_library/00_Plan.md), its [Functional](../../design_plans/09_points_library/Functional.md) and [Design](../../design_plans/09_points_library/Design.md). 1d (merging and importing libraries) is parked by G7: it is an `idea` issue at the close, not a step. Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q1.4 | an existing Run's own folders | a point with a non-empty folder of its own stays the Run's own under `library = true`; nothing is rewritten; `adopt` joins it when the developer chooses (2026-11-13) |
| G7 | 1d | parked as an `idea` issue (2026-11-14) |
| G8 | `--rerun` of a pooled point | `--plan` and the run's start name the other Runs it changes; nothing is refused (2026-11-14) |
| A1 | approval of design plan 09 | yes (2026-11-14) |

**Assumptions that stand:**
1. A library key is unchanged: `library.key` (`framework/runner/library.py:41`) is not touched. Nothing reruns because of this round.
2. No file of an existing Run is moved or rewritten by the flip.
3. Stable docs are not edited: `cp -rL` and the lock's caveat go under the live doc's **Stable pages need**.
4. No work dir is written.

## Found while planning (verified at `e6c695a`)

- **The run's start already names the Runs a rerun replaces.** `pool_points` (`framework/runner/cli.py:1532-1563`) says `--rerun replaces the library point <name> for every Run that links it: …`, from the library's index (`known["runs"]`). G8's notice exists at the start; only `--plan` lacks it. → 3.1 reuses `pool_points`' reading for `--plan`, and does not rebuild the start's line.
- **Links are made at the run's start and by a point's own run:** `pool_points` calls `library.link(plan)` (`cli.py:1544`), and `execute.py:660` links again (idempotent, a cluster job's too). `link_into` (`library.py:85-105`) refuses a non-empty own folder. With the own-folder rule at plan time, neither is reached for an own folder.
- **`_planned_points`** is `cli.py:500-511`, the rule at `:509`.
- **`[errand.library]`** is `run.toml:167-172`, default `false`.
- **No fixture config sets `library`** (`grep -rln library tests/fixtures/work/configs` finds only a Sherpa card), so every fixture flips with the default. 13 test files name `points/` or `folders.points` (`grep -rln`); 2.1 reads each.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts | none | XS |
| 1 | [The own-folder rule](P1_own_folder.md) | an existing Run with own folders, under `library = true`, plans, runs and draws as before, with the one line | 0 | S, 1.1 |
| 2 | [The default flipped](P2_default.md) | a new errand pools with no key written; the suite passes | 1 | S–M, 2.1 |
| 3 | [What the user is told](P3_notices.md) | `--rerun --plan` names the other Runs; the cluster's line; live doc; full suite | 2 | S, 3.1–3.3 |

Frontier: in order.

**Milestones.** None mid-round. The round ends at 3.3.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/library-default.md` (`affects: outputs, housekeeping, settings-errand`), begun at 1.1.
- **Mark the source** with ` · closed <step>` in the design file.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The rule | `(configuration.library and not library.own_folder(plan)) or library.linked(plan)` at `cli.py:509`; `library.own_folder(plan)` is True when `plan.folders.points / plan.point.name` is a real folder (not a link) holding anything | Design P1 |
| R2 | The line | once a run, and in `--plan`, when any point is its own while `configuration.library` is on: `library: N point(s) of this Run are its own, not pooled: heimdall library adopt <A>/<E>/<R> pools them` | Functional §2 |
| R3 | `link_into`'s refusal | kept, for a folder that fills between the plan and the link | Design P1 |
| R4 | The fixtures | a test that asserts a point's folder is a folder gets `library = false` in its fixture config or its scratch template, each named in the commit; the library's tests cover the default | the smallest change that keeps each test's meaning |
| R5 | `--plan`'s rerun notice | the plan's listing, with `--rerun`, prints `rerun pools: N library point(s) that other Runs link too, replaced for them as well:` and one line an entry (its key's 16 characters and its Runs), from the same index `pool_points` reads | G8 |
| R6 | The cluster's line | `heimdall cluster` (and `--dry-run`), when any configuration pools: Functional §5's line, once | Functional §5 |
| R7 | The parked issue | at the close, not in this round: `.plans/Issues.md` gains "Library merge and import" (`idea`) with C3's evidence, the audit's conflict table and the one case that could pool | G7 |

## Always / Never

- **Always:** no file of an existing Run moved or rewritten; a library key the point's identity, unchanged.
- **Never:** an automatic `adopt`; a change to what a key hashes; a stable page edited.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | not started | |
| 1.1 | not started | |
| 2.1 | not started | |
| 3.1 | not started | |
| 3.2 | not started | |
| 3.3 | not started | |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | the default; `false`; `"only"` | 2.1 |
| Functional §2 | an existing Run's three cases; the line | 1.1 |
| Functional §3 | `--rerun` named at `--plan` and at the start | 3.1 (`--plan`); the start's exists (Found while planning) |
| Functional §4 | `cp -rL` | the live doc's Stable pages need (3.3) |
| Functional §5 | the cluster's line | 3.2 |
| Functional §6 | merging, parked | R7, at the close |
| Design P2 | I-135 does not block | the live doc's sentence (3.3) |
