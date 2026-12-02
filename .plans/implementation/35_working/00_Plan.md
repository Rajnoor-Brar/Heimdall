# Round 35: the working layer and each page's numbers

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md) (Q18's picks), against `909c126`. The shared rules are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q18.** The first picks: C1–C9, R1, F1, F5, H6.

**Assumptions written for this round** (not asked at design 16's gates; the developer corrects any before the order to build, else they stand):
1. **H6's csv is on by default** (`output.numbers = true`): small, and it is the transparent-numbers rule extended to the picture. A page's folder gains one file a page.
2. **F5 is off by default** and writes a separate file (`<page>.working.<fmt>`), so the page sent to a paper is never the annotated one.

## Found while planning (at `909c126`)

- **`PageNumbers.method`** is made in round 23 (P1) for exactly this: each step's choice and factor.
- **A detached worker re-runs `args.argv`** (`cli_plot.py:221`, `:233`), so a new flag travels with it.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P7d](P7d.md) | H6, F5 | each step's check; pages byte-identical | round 32 | M (2 steps) |

The fast suite runs at the phase's end, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| H6 | on | assumption 1 |
| F5 | off, its own file | assumption 2 |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: an existing page changes only where a step or an assumption says it does, and `changed.txt` (scratch) lists it.

## The ledger

| Source item | Home |
|---|---|
| catalogue H6 | P7d.1 |
| catalogue F5 | P7d.2 |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds to 35, no pause), committed as `440140f`; its colours moved into palettes.toml's `[working]` as `1d67ee0`. The whole suite at `440140f`: 8 failed, 4043 passed, 3 skipped. The failures were the seven known (the palette floors, `test_twelve_curves…`, `test_mpl_cycles_mkhtmls…`, the flaky `test_the_runs_together_by_their_marks`) and the colour rule, which `1d67ee0` fixes. After it, `test_palettes`, `test_landscape`, `test_mpl_drawing` and `test_statstable` show only the known palette-floor failures, and ruff is clean. The copy at r35: 0 of 2952 drawn files changed; 492 `<page>.numbers.csv` written; the sets measured again, with their landscapes drawn. The landscape's legend was moved above the side curve, `21015f0`, after it was seen on the copy.
