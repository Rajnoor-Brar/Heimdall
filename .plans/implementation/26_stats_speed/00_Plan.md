# Round 26: the bar graphs faster; items 11 and 12

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q14 (the wrap-up's).** Bar graph PNGs byte for byte.
- **Q15.** Items 11–12 in a csv and the html summary; the PDF summary gets item 11's table and item 12's top 10 pages; a curve's rank on its page only with `legend.metric = "rank"`.
- **Q16.** The metrics are vectorised only if A.4's profile shows metrics plus ranking above 5 % of the stage.

**Assumptions written for this round:**
1. `[stats] best_n = 5` is a new int key, ≥ 1.
2. `heimdall rank --by-value` prints item 11's table; `--by-page PAGE` prints one page's leaderboard.
3. The split of `bars.py` keeps its plugin loading (`statstable.bars()`, `plugins.load` by path): the new files are siblings it loads.

## Found while planning (at `909c126`)

- **`bars.py`** is 1040 lines, the one entry of `tests/runner/test_sizes.py`'s `LEFT` (I-168).
- **The ranking's per-page losses** exist (`stats/ranking.py`, stage `page_loss`, `:432`); marginals at `:430`, `:491`.
- **I-168's profile:** `bars.page` 317 of 334 s; metrics 1 s; ranking 0.1 s.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P6](P6_statistics.md) § A | the bars on the canvas; `bars.py` split; numbers in memory; profiled | PNGs byte-identical; `bars.py` off `LEFT`; times logged | round 25 | M (4 steps) |
| [P6](P6_statistics.md) § C | items 11 and 12 | their csv, html, PDF tables and `rank` flags | § A | M (2 steps) |

The fast suite runs after § A, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| metrics vectorised | only if measured above 5 % | Q16 |
| items 11–12 | read the ranking's losses, no new arithmetic | they are views of numbers already made |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: `statistics.csv` and every ranking identical to before on the copy.

## The ledger

| Source item | Home |
|---|---|
| design 16 P6 § A.1–A.4 | A.1–A.4 |
| design 16 P6 § C.1–C.2 | C.1–C.2 |
| I-168 | A.1, A.2 (its fixes for the bars); its "one format" choice: closed by the wrap-up's Q14 (both kept) |
| Q14 (wrap-up), Q15, Q16 | the gate |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds 26 to 35, no pauses): A.1 `c74b7e0`, A.2 `512fbe2`, A.3 `acaf712`, C.1 `c3cd073`, the untrimmed best `801a4db` (the developer's word), C.2 `bbb889f`; fast-suite fixes `de8ff70`. Fast suite: 12 failed, 3754 passed; six fixed in `de8ff70`, the six left the known palette floors (round 25's open question, left as they are). Slow suite at `de8ff70`: 131 passed (27 min 43 s). Copy: bar files byte-identical, CSVs identical, the stats stage 207 s → 144 s. Closed.
