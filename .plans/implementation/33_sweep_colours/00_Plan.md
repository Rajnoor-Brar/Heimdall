# Round 33: a sweep's curves coloured by value

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md) (Q18's picks), against `909c126`. The shared rules are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q18.** The first picks: C1–C9, R1, F1, F5, H6.

**Assumptions written for this round** (not asked at design 16's gates; the developer corrects any before the order to build, else they stand):
1. **`auto` is the default, past 8 curves:** an existing sweep page of 9 curves or more changes (colours from viridis, a colour bar for its curves); 8 or fewer are byte-identical.
2. **viridis** is the colormap: perceptually even and readable in grey. `curves.colormap` takes any matplotlib colormap name, checked by `check`.
3. **A page is a sweep** when its curves differ in one quantity alone (the set's `values`); a page whose curves differ in two keeps the palette.

## Found while planning (at `909c126`)

- **The pens** are made in `_pens` (`mpl/backend.py:298-321`): the palette in turn, then the line styles; `_served_again` (`:54`) warns when it wraps, which `auto` makes rare.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P7b](P7b.md) | R1 | each step's check; pages of ≤ 8 curves byte-identical | round 32 | M (2 steps) |

The fast suite runs at the phase's end, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| the threshold | 8 curves | the catalogue's: past about eight a legend stops being read |
| the colormap | viridis | assumption 2 |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: an existing page changes only where a step or an assumption says it does, and `changed.txt` (scratch) lists it.

## The ledger

| Source item | Home |
|---|---|
| catalogue R1 | P7b.1–P7b.2 |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds to 35, no pause), committed as `19bd00d`. Its tests (`-k colour_by`, `-k colour_bar`, the three `test_style_read` rows) pass, and each new test fails on the old code. The fast suite at `19bd00d`: 7 failed (the six palette floors and the flaky `test_the_runs_together_by_their_marks`), 3867 passed, 3 skipped. The copy at `19bd00d`: `changed33.txt` has 0 lines of 2952 files: no page of the copy has more than 8 curves of one quantity, and every other page keeps its bytes. Both suites at the round's end run once, at round 35's commit.
