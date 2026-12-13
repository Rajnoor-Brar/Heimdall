# Round 52 · The stats views' layout: one sizes table, measured text, the duet family, sensitivity, distribution

Stage 3. Written 2026-12-08 from [design plan 26](../../design_plans/26_view_layout/00_Plan.md), against `d978e3a`. Ordered built by the developer on 2026-12-08 (design 26's D6: before round 51's P2).

## The gate

Design 26's answers, 2026-12-08: D1 `[layout]` in `framework/stats/style.toml`, overridable by a style.toml's `[stats]`; D2 duet_overview a file per pair (the per-pair duet in the landscape's look) and an index; D3 duet_matrix a strip of fixed values above each row and `row_gap`; D6 this before round 51's P2. D4 (distribution's two looks, `mpl` default) and D5 (labels from the quantities' labels, wrapped) stand as recommended.

Planner's decisions (R):
- **R1 Named sections, not a per-view wildcard.** The look's vocabulary (`schema/look.toml` `[keys.stats]`) checks each key by its full name, so the layout is `[layout]` (shared) plus `[duet]`, `[leaderboard]`, `[sensitivity]`, `[distribution]` keys of their own; a generic `[layout.<view>]` would need a pattern the vocabulary has not. Said here so it can be overturned.
- **R2 P1 moves numbers, changes no drawing.** The table's defaults are today's constants, so P1's pages are byte-identical (its check), and each later step's change is its own.
- **R3 `layout` is in a view's stamp** (`views.READS`), so a layout key redraws the views that read it and no number is measured again.
- **R4 The visual check** is a scratch copy of the reference set's tables (`forge/scratch/round52/all/`, CSV and JSON only, from the study's 10M set read in place), drawn by `forge/scratch/round52/draw.py` to PNGs, looked at and kept per step. Never committed, never named in history.

Assumptions standing: only drawings change (no table, CSV column, number or identity); tests draw from fixtures in `forge/scratch/`.

## Found while planning (at `d978e3a`)

- Sizes are module constants: `compose.py:38-41` (`WIDTH`, `PANEL`, `ROW`, `FRAME`, `WORDS`), `grid.py` (`PRINT`, `ROOM`, `fontsize=6` twice), `bars.py` (`fontsize=7`), `lines.py` (`markersize=3`, `linewidth=1.2`), `steps.py` (`linewidth=1.2`).
- A facet's title is set per panel at `page.small` (`compose.py:211`): the duet matrix's overlap.
- The per-pair `duet` (`views.toml` `[views.duet]`, `sides`) already has the landscape's shape; its lines take the value map's colours (`lines.py` `palette`), legends sit inside, `subplot_mosaic` ratios 3:1 fixed (`compose.py:137`).
- `bars` puts labels as tick labels and its legend `lower center` above the axes (`bars.py:59`), in a 7.2 in figure: the leaderboard's sliver.
- The landscape (plot side, `plot/engine` or `runner/plot*`, round 26) is the look to reach: read at P3.1 for its marks and line styles.

## Phases

| Phase | What | Check | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_table.md) | `[layout]`: every size from the look; vocabulary; stamp | the views' tests; the reference set's pages byte-identical | — | S |
| [P2](P2_text.md) | text measured: label columns, the plot's share, wrap/shrink/cut, the clip check; the leaderboard | view tests; the leaderboard drawn | P1 | M |
| [P3](P3_duets.md) | duet in the landscape's look; duet_overview per pair + index; duet_matrix strip, `row_gap`, aspect | view tests; the three drawn | P2 | M |
| [P4](P4_sensitivity.md) | sensitivity: cells' least size, wrapped terms, the bar sized | view tests; drawn | P2 | S |
| [P5](P5_distribution.md) | distribution: `mpl` and `root` looks, wider panels | view tests; drawn | P1 | S |
| [P6](P6_close.md) | live doc, the reference views redrawn, the suites (⏸), hand-over | test_docs, fast, slow | P1–P5 | S |

## How a step is done

As round 51's: test first, failing on the old code; the change; the step's named check; the visual check (R4) where the step draws; the live doc `docs/live/view-layout.md`; one commit by named paths, `(round 52 P<n>.<m>)`.

**Stop rule:** a failure outside the step goes to `Implementation_Issues.md`; the step `blocked` if it depends on it; the work goes on.

## Always / Never

- Always: a size from the look; every figure checked for clipped text after drawing (P2.3 on).
- Never: a number of points or inches in a form after P1; a table or number changed to make a figure fit; a write into a work dir.

## Decision log

- 2026-12-08: R1–R4 by the planner.

## Ledger (design 26)

| Item | Home |
|---|---|
| The layout table (D1) | P1 |
| Text measured; nothing clips | P2.1–P2.3 |
| leaderboard | P2.4 |
| duet (landscape look), `bar_gap`, `duet.scale` | P3.1 |
| duet_overview (D2) | P3.2 |
| duet_matrix (D3), aspect | P3.3 |
| sensitivity | P4 |
| distribution (D4) | P5 |
| labels (D5) | P2.2 |
| every view with an edge bar: `bar_gap` | P3.1 (sides), P1 (the colour bar's pad) |

## Progress
- P1, P2 built (`d95a3162` and before). P3 built `5e3f8e6f`: one file of pages a view (the developer's), the duets (overview in duet/, ink profiles marked at their least), duet_matrix strips; the developer's mid-round asks, parallel `nodes_sorted`/`loss_inversed`. Targeted tests 828 passed; failures seen only while another session's suite shared pytest's basetemp (both pass alone), I4 (round 51), MAP regenerated since.
- P4 (sensitivity: 2 s.f., `least_share` "·", × wrapped, pages past 40) and P5 (distribution `look` mpl/root, named thresholds, `columns`, `aspect`, metric titles) built; drawn: forge/scratch/round52/png/p4a, p5a (mpl), p5b (root). Their view tests written, run when pytest is free.
- P6 done (its log): docs, the redrawn views, the suites of 2026-12-09. The developer's later asks are committed (`7e911aab`, `472ff85a`).
- 2026-12-13: the duets' contour, the developer's order: `[duet] form = "contour"`, `levels`, `best_lines` (`41d771b0`, V603, `docs/live/duet-contour.md`); a pair of numbers is a contour, the rest grids, said; drawn on round 52's abhas copy (sampletype × pomset, ptref × ptmin). Tests: 870 passed of the touched files, the one failure I4. **Suites at `1c884bdf`** (2026-12-13, alone, light; one run for every open round): fast 8 failed, 5108 passed, 7 skipped, 24:51 (`~/Himinbjorg/forge/logs/suite-fast-1c884bdf.log`); slow 173 passed, 17:45 (`suite-slow-1c884bdf.log`). The 8 were all failing before: `test_palettes` ×4, `test_mpl_drawing`'s twelve colours, `test_plot`'s mkhtml line styles (I-207's palettes), `test_docs`' tool-folder page (round 51's rt2yd, I4), `test_runs`' date-pinned lost run (round 56's note: it ages out). **Round 52 done; waiting for review.** Open for the developer: I1, I4, I5–I11 (I9's contour duet is closed by `41d771b0`, but not its colour bar's 4 decimals).
