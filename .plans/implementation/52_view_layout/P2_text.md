# P2 · Text measured, nothing clipped

## P2.1 Text sizes from the look · S
- **Acceptance:** `[layout.text]` `title`, `label`, `tick`, `legend`, `cell`, `note` (pt), every form and composition setting its text from them (titles, axis labels, ticks, legends); `least` the smallest any text may shrink to.
- **Check:** form tests (each text's size the look's).

## P2.2 Labels measured; the plot keeps its share · M
- **Acceptance:** a labelled form's (`bars`, `intervals`, `dots`, `grid`, `table`) label column is the widest label's width, measured at the figure's size; the figure widens so the plotting area is at least `layout.plot_share` (0.5) of it, up to `layout.width_most` (the page's width less its margins); past it labels wrap on a word boundary (`layout.wrap` lines at most), then shrink to `text.least`, then are cut with "…" (said in the notes). Quantity labels from `labels.toml` (D5), as now.
- **Check:** a form test with long labels: the axes' width share and no label cut short of the rules.

## P2.3 The clip check · S
- **Acceptance:** after a figure is laid out, every text's window extent lies inside the figure; one that does not is a note, `<view>: text clipped: "<text>"`, written in the view's CSV header and said by the stats stage.
- **Check:** a test drawing a figure forced to clip (a too-narrow width) and one that does not.

## P2.4 The leaderboard · S
- **Acceptance:** the reference set's leaderboard: labels whole (wrapped if they must), bars at least half the width, the categories' legend above the plot outside it in as many columns as fit, nothing clipped (P2.3 quiet).
- **Check:** the leaderboard's test; drawn (R4).

## Log
- 2026-12-08 P2.1–P2.4 built: [layout.text] title/label/tick/legend/note/least, plot_share, width_most, wrap (look.toml checks each); forms/fit.py (texts as rc while composing; fit: widen, wrap with the height grown a row a line, shrink, cut, said; clipped: drawn texts past the edge, a tick label only when drawn); views.clips_said names the note by the view and says it once. The leaderboard meets P2.4 by these alone (drawn: labels whole on two lines, bars over half, legend above, no clip). Checks: test_fit 4; test_views 62; views_stage/stats_graph/draw_stamps/forms/look/house 135 (draw_stamps' CHANGED gains the new keys). Note: test_draw_stamps' every-key test takes ~4 min (fit redraws each figure a few times).
