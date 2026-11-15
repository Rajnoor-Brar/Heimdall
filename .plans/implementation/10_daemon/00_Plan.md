# Implementation round 10: no daemon; the verdict recorded, the cheaper step measured

Status: planned 2026-11-14 against the code at `e6c695a`. Stopped 2026-11-15 at the ⏸ after 0.1: a trivial call measured over 300 ms warm, under load; the developer decides (P0_measure.md).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 10](../../design_plans/10_daemon/00_Plan.md), a single file. Nothing is built: the daemon is not made (Q7.1), and lazy imports are an issue, not a round (Q7.1's "the cheaper steps become an issue"). This round re-measures the verdict, writes it where a decision may be written, and measures completion so the close's issue carries numbers. Where this file and the design disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q7.1 | the daemon | not built; the cheaper steps become an issue (2026-11-13) |
| Q7.2 | the design | one decision note: considered, not built, why, when to look again (2026-11-13) |
| G-live | the note in a live doc, not the stable page | yes (2026-11-14) (Found while planning) |
| A1 | approval of design plan 10 | yes (2026-11-14) |

**Assumptions that stand:**
1. No code changes in this round. A line of `framework/` that changes is outside it.
2. The measurements are taken on the lab PC, warm, three times each, under `taskset -c 0-5 nice -n 10`, as the design's were.
3. Stable docs are not edited (Found while planning).

## Found while planning (verified at `e6c695a`)

- **The note cannot go in `docs/stable/design/decisions/architecture.md`.** The design writes it there at the close, but stable docs are edited only by crystallising ([work](../../../docs/rules/work.md) §5: a decision is stated "in a live doc's **Decisions**, or as a decision note once crystallised"; AGENTS.md: never edit stable docs unless ordered). → R1: a live doc, `docs/live/no-daemon.md`, whose Decisions hold the note and whose Stable pages need names `architecture.md`. Crystallising moves it.
- **The note's id is not `V3xx`.** The highest decision id in `docs/stable/design/decisions/` is V262 (`grep -rhoE '\bV[0-9]{3}\b' docs/stable/design/decisions/ | sort -u | tail -1`). Live docs give "notes with new ids" (work §live docs), so the id is the next free one when 1.1 runs, after every other round's live doc is read for ids it took (R2).
- **I-50 does not make numpy, YODA and matplotlib lazy today; it is the plan to.** The design's "as I-50 does for numpy, YODA and matplotlib" reads I-50 (`.plans/Issues.md:166-167`, `decided`, "After the split, only numpy, yoda, matplotlib and `stats` import lazily") as done. What is true today: no module of `framework/runner/` imports numpy, yoda or matplotlib at its top (`grep -ln '^import numpy\|^import yoda\|^import matplotlib' framework/runner/*.py` is empty). → R4: the close's issue says the second, and cites I-50 as the split it overlaps.
- **`cli.py`'s top imports** are as the design says: `cluster` (`:28`), `setup` (`:32`, which imports `urllib.request` at `setup.py:32`), with `execute, house, library, …, statstable, sweep, tools` (`:30`), `doctor` (`:31`) and `events`, `watch` (`:36-37`). 0.1's `-X importtime` gives each its share.

## Execution map

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Measure](P0_measure.md) | the design's table re-measured, and completion timed, in `Measure.md` | none | XS |
| 1 | [The verdict recorded](P1_note.md) | the live doc holds the note; the issue's text drafted for the close | 0 | XS, 1.1 |

Frontier: in order.

**Milestones.** ⏸ after 0.1 only if a trivial call exceeds 300 ms warm: the verdict's bar is crossed, so 1.1 is not written; the round stops with `Measure.md` and the report says the design's verdict no longer holds by its own bar (the developer decides).

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **Mark the source** with ` · closed <step>` beside the design's headings.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Outside the step's scope: an Implementation_Issues entry, the step `blocked`, go on.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | Where the note lives | `docs/live/no-daemon.md` (`id: live-no-daemon`, `affects: decisions-architecture`, the id `MAP.md` gives `architecture.md`), Decisions holding the one note; Now holds: "Heimdall has no daemon; each call is a fresh process"; Stable pages need: `architecture.md` gains the note at crystallising | stable docs are not edited |
| R2 | The note's id | the next free `V` id after every `docs/live/*.md` and `docs/stable/design/decisions/*.md` is read | ids do not collide across live docs |
| R3 | The note's text | the design's, at most 300 characters, with 0.1's numbers and date in place of the design's; "Gave up: ~0.1 s a call" kept if 0.1's import share is within 50–150 ms, else the measured figure | the design's text, the numbers current |
| R4 | The close's issue | drafted into `Measure.md`'s last section, not written to `.plans/Issues.md` (the close writes it): the design's text, its numbers from 0.1, "I-50 plans numpy, yoda, matplotlib and `stats` lazy after its split; no `runner/` module imports the first three at its top today", the completion timing, and **Done when** as the design's | the close owns Issues.md |
| R5 | Completion's timing | `heimdall __complete heimdall run ` timed three times warm (`/usr/bin/time -f %e`, or bash's `time`), and `python -X importtime framework/bin/run __complete heimdall run ` read for the same imports | the design's "measured first" |
| R6 | The audit's full design | kept in git: the close's commit that deletes `.plans/Audit/07_Daemon.md` is the one the note's record names; the live doc says "the full design: audit 07, in git before the close of round 10" | Q7.2 |

## Always / Never

- **Always:** numbers measured, not copied from the design.
- **Never:** a daemon, a zygote or a socket server; a code change; a stable page edited; `.plans/Issues.md` written in this round.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done ⏸ | (this commit) |
| 1.1 | waiting (the ⏸ of 0.1) | |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Vetting | the three timings; the import table | 0.1 |
| Q7.1 | not built | Always / Never |
| Q7.2, The decision note | the note | 1.1 (R1–R3) |
| The cheaper step | the lazy-imports issue | 1.1 drafts it (R4); the close writes it |
| The cheaper step | completion from a cache, measured first | 0.1 (R5), in the issue |
| The decision note | the audit's design kept in git | R6, at the close |
