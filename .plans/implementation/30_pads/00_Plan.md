# Round 30: pads, each against its own reference

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q12.** Several pads, each against a different reference (curves or data), with the kinds `ratio`, `difference`, `pull`.

**Assumptions written for this round:**
1. `ratio = true` with no `[[plot.pads]]` is exactly one ratio pad against the page's reference: every existing page draws as before (byte-identical).
2. `reference = "fit:<label>"` is refused until round 31 lands, with a message naming it.

## Found while planning (at `909c126`)

- **The ratio pad today:** `mpl/backend.py:343-420` (`_figure`), `ratio.heights`, `ratio.gap`; overflow marks `:847-905`.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P5d](P5d.md) | items 6 | each step's check | round 25 | M |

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
| design 16 P5d | P5d's steps |
| the developer's items 6 | P5d |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds 26 to 35, no pauses), `83041b5`. Rounds 29, 30 and 31 were built in one tree and committed one concern a commit (split by snapshot; round 30 tested alone at its commit too). The whole suite at `819d7fe` (all three; iminuit from scratch on `PYTHONPATH`): 7 failed, 3985 passed, 3 skipped: the six known palette floors and the flake filed in round 27. Copy at `819d7fe`: no page changed from round 28 (`changed31.txt`, 0 lines): every new key defaults to the earlier look. Closed.
