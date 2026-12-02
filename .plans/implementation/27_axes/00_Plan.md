# Round 27: axes: edge labels, grids, categorical and integer axes

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q13.** Integer bins: where an integer value's bin sits (`centre`, `left`, `right`), drawing only.
- **The developer's item 1:** the edge labels rest inside their pad, by default.

**Assumptions written for this round:**
1. `axes.edge_labels = "inside"` is the default: every page with a joined ratio pad changes (its lowest label shown, resting on the edge). `changed.txt` lists them.
2. Categorical names longer than the bin's width are rotated 45°; no other layout is tried.

## Found while planning (at `909c126`)

- **YODA 2.5.4's discrete axes** (probed 2026-11-30): `yoda.BinnedHisto1D(["a","b","c"], "/x")` is a `BinnedHisto<s>`, its `xEdges()` the names; `BinnedHisto1D([1,2,3], …)` a `BinnedHisto<i>`. Fixtures are made with these calls.
- **`_below_joint`** (`mpl/backend.py:487`) drops the main pad's lowest label at the joint today.
- **`axes.grid`** exists (`backend.py:555`).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P5a](P5a.md) | items 1, 5, 7, 8 | each step's check | round 25 | M |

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
| design 16 P5a | P5a's steps |
| the developer's items 1, 5, 7, 8 | P5a |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds 26 to 35, no pauses), `9abeb93`. The whole suite (fast and slow together, at `9abeb93`): 7 failed, 3924 passed, 3 skipped. Six are the known palette floors (round 25's open question), one a flake found before this round (Implementation_Issues). Copy: every page changed (edge labels inside, on every page with a tick on a frame's edge), no bar graph; `changed27.txt`. Closed.
