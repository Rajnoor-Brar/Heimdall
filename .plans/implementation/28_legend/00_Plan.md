# Round 28: the legend: header gap, scale, fills, the fixed quantities

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q14.** Legend scaling is font size and spacing: `legend.scale` over `text.legend`, `text.header`, `legend.spacing`, `legend.header_gap`.
- **Q14 (fills).** solid, hatch patterns, outline, stacked.

**Assumptions written for this round:**
1. `legend.header_gap`'s default reproduces today's gap (measured on a fixture page at P5b.1), so no page changes until it is set.
2. `legend.quantities` defaults to `none`.

## Found while planning (at `909c126`)

- **The legend today:** `mpl/backend.py:597-628`, the header passed as matplotlib's legend `title` (`:622`), which sits at `labelspacing` from the entries: a private packer, hence P5b.1's own box.
- **Fills:** `backend.py:800-813`; `[[fill_between]]`: `:777-799`.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P5b](P5b.md) | items 2, 9, 10 | each step's check | round 25 | M |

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
| design 16 P5b | P5b's steps |
| the developer's items 2, 9, 10 | P5b |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds 26 to 35, no pauses), `56df070`. The whole suite (fast and slow together, at `56df070`): 11 failed, 3944 passed, 3 skipped. Six are the known palette floors (round 25's open question), one the flake filed in round 27. Four were `test_plot.py::test_mpl_finds_each_alpha_as_paint_does`: its hand-made fill dict lacked the new `style` key. It now comes from `_fill_of`, as the invariants want a fake (4 passed). Copy: no page changed (`changed28.txt`, 0 lines), as the round's keys all default to the earlier look. Closed.
