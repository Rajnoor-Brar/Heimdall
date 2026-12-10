# P3 · The duet family

## P3.1 The per-pair duet in the landscape's look · M
- **Acceptance:** read the landscape's drawing first (its marks, line styles, legend, title and subtitle). Then `[views.duet]`: cells at `duet.aspect` (1 square; >1 wider), the grid's size `duet.scale` against the text; best/top/ran marks as the landscape's; the side profiles in ink, best solid, mean dashed, worst dotted (a `lines` option `ink = true`: series told apart by dash and marker alone); one legend above the figure; a title (`<q> × <r>`) and a subtitle saying what each cell is (`duet.cell`) and what was profiled over; `layout.bar_gap` between each side and the grid, and the colour bar's.
- **Check:** view tests; the reference set's duets drawn (R4).

## P3.2 duet_overview: a file per pair, and an index · S
- **Acceptance:** `[views.duet_overview]` `split = "pair"`, each file the P3.1 figure; its one page, `index`, a grid of the pairs' figures at `duet.index_columns`, each labelled, placed by `layout.tile` as a sheet is. The summary shows the index.
- **Check:** view tests (files listed by `listing`, the index); drawn.

## P3.3 duet_matrix: a strip a row, `row_gap`, aspect · S
- **Acceptance:** a facets composition with `strip = true` names a row's fixed values once in a strip above it (`<q> = v · <r> = w`, the quantities' labels) instead of each panel's title; `layout.row_gap` (inches) between rows; the panels' cells at `duet.aspect`. Long strips wrap (P2.2).
- **Check:** view tests (no panel title; the strips' texts); drawn.

## Log

## Developer's requests and answers, 2026-12-08 (supersede P3.2 where they differ)
- The per-pair figure is already `duet`'s (views/duet/<q>-<r>). **The overview is views/duet/overview.pdf (+ .png)**: duet_overview no longer a view folder of its own; P3.2's index becomes this one file.
- **The profiles in ink:** best solid, mean dashed, worst dotted, all black (P3.1's `ink`).
- **Multi-page:** a view of many pages writes one `<view>.pdf` holding every page; its PNG pages kept, one a page, for the summary's web page and the report; **one `<view>.csv`** with a column naming each row's page. No per-page PDF or CSV. (Applies to every view with more than one page: strata, duet, duet_matrix, consensus, …)
- 2026-12-08 P3 built (untested while another session's fast suite held pytest): one job a view, its pages one `<view>.pdf`, a PNG a page, one `<view>.csv` (`page` column); file names dashed; summary sets `\includegraphics[page=N]`. Duet: title `<q> × <r>`, subtitle, one legend above the top side, ink profiles (`lines` `ink`), `duet.aspect`, `layout.bar_gap`; overview an `alone` item of duet (overview.pdf), `[views.duet_overview]` removed. duet_matrix: facets `strip = true` (strip_row/strip_column), `layout.row_gap`, aspect. Drawn and looked at: forge/scratch/round52/png/p3b.
- Developer's mid-round asks, 2026-12-08: parallel `nodes_sorted = true` (values by marginal loss, the marginals' order, best lowest as the loss axis) and `loss_inversed = false` (true: loss axis downward via `axes` `inverted`, sorted values with it). Drawn: p3b/parallel.png, p3c/parallel.png (inversed).
