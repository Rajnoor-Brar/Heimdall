# Round 29: Rivet's reference data in `overlay` and in `[plot.data]`

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **The developer's item 3:** Rivet data objects in `overlay`.

**Assumptions written for this round:**
1. A test's reference file is a small YODA written into the test's scratch and put first on `RIVET_DATA_PATH`; the stack's real files are read, never written.

## Found while planning (at `909c126`)

- **Rivet 4.1.4's Python** (probed 2026-11-30): `rivet.findAnalysisRefFile("<ANA>.yoda")` returns the stack's `share/Rivet/<ANA>.yoda.gz`; its objects are `/REF/<ANA>/…` `Estimate1D`s with `stat` and `sys` sources.
- **`overlay`'s parser:** `cli_parse.py:213-219`; `data_source`: `plot_data.py:110-130`.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P5c](P5c.md) | items 3 | each step's check | round 25 | M |

The fast suite runs at the phase's end, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| the gate's answers | as above | the developer's words, 2026-11-30 |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: an existing page changes only where the gate or an assumption says it does, and `changed.txt` (scratch) lists it.

## The ledger

| Source item | Home |
|---|---|
| design 16 P5c | P5c's steps |
| the developer's items 3 | P5c |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds 26 to 35, no pauses), `ba5f78c`. Rounds 29, 30 and 31 were built in one tree and committed one concern a commit (split by snapshot; round 30 tested alone at its commit too). The whole suite at `819d7fe` (all three; iminuit from scratch on `PYTHONPATH`): 7 failed, 3985 passed, 3 skipped: the six known palette floors and the flake filed in round 27. Copy at `819d7fe`: no page changed from round 28 (`changed31.txt`, 0 lines): every new key defaults to the earlier look. Closed.
