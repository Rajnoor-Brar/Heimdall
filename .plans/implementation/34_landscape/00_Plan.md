# Round 34: the tuning landscape

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md) (Q18's picks), against `909c126`. The shared rules are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q18.** The first picks: C1–C9, R1, F1, F5, H6.
- **Q15.** Items 11–12 (round 26) give the leaderboards the landscape rings.

**Assumptions written for this round** (not asked at design 16's gates; the developer corrects any before the order to build, else they stand):
1. **The landscape belongs to the stats stage:** it reads the ranking, so it is drawn by `write_set` beside the bar graphs, into `stats/<set>/landscape/`, and `--no-stat-bars` turns it off with them ("just tables").
2. **More than two quantities are profiled:** a pair of values takes the lowest loss over the others, and the page says "profiled over …". One page a pair; no paging by the others' values (a set of 4 quantities draws 6 pages, not hundreds).
3. **On by default** (`[stats] landscape = true`) for sets of two quantities or more.

## Found while planning (at `909c126`)

- **The ranking's marginals** (`stats/ranking.py:430`, `:491`, `:550`) and per-page losses (stage `page_loss`, `:432`) exist; the landscape adds no arithmetic but the profile.
- **The bar graphs' plugin** is loaded by path (`statstable.bars()`, `:67`); the landscape is a sibling loaded the same way.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P7c](P7c.md) | F1 | each step's check; a fixture set's landscapes drawn | round 26 (and round 22's `bars_wanted`) | M (3 steps) |

The fast suite runs at the phase's end, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| where | the stats stage | assumption 1 |
| over 2 quantities | profiled, one page a pair | assumption 2 |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: an existing page changes only where a step or an assumption says it does, and `changed.txt` (scratch) lists it.

## The ledger

| Source item | Home |
|---|---|
| catalogue F1 | P7c.1–P7c.3 |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds to 35, no pause), committed as `b0d554b`. Its tests (`test_landscape.py`, `test_statstable.py -k landscape`) pass. The fast suite at `b0d554b` (after the two fixes in the notes): only the known failures (the palette floors and the flaky `test_the_runs_together_by_their_marks`). The landscapes drawn and seen on a fixture of 6 × 7 × 2 points. The round changes no page's drawing, so the copy is drawn once, at round 35, where its sets are measured again (the stamp) and their landscapes seen.
