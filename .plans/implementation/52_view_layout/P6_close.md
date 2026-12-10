# P6 · Close

## P6.1 Docs · XS
- **Acceptance:** `docs/live/view-layout.md` complete: every key, its default, what it moves; D1–D5, R1–R4.
- **Check:** `tests/runner/test_docs.py`

## P6.2 The views redrawn · XS
- **Acceptance:** the reference set's views drawn from the scratch copy, before (P1's) and after, shown to the developer. The study's own set is redrawn only on the developer's order (`heimdall u-res stats <A>/<E>/<R>`).

## P6.3 The suites ⏸ · S
- **Acceptance:** fast, then slow, each alone; counts in Progress; asked before running.

## Log
- 2026-12-09: P6.1 live doc complete for every key so far (wrap 3, consensus.legend_at, the report's pages). P6.2: after-images (forge/scratch/round52/png/p6, p7) sent to the developer. P6.3: fast then slow started detached, one after the other (the developer's order to run them, from the earlier session); counts below once they end.
- 2026-12-09, P6.3 suites (after be83b19b; the contour commit ca436f52 tested alone after): fast 7 failed / 4794 passed / 6 skipped in 2011 s, all 7 the developer's I1 (palettes ×4, twelve colours, mkhtml line styles) and I4 (rt2yd's page); slow 173 passed in 1517 s. Then forms, views and docs: 762 passed, I4 deselected.
- 2026-12-09: the developer's density check done (Issues I6–I11 filed). Open for the developer: I1, I4, I5–I11; whether duets get a contour option and `[duet] levels`.
- 2026-12-09, later: the developer's pareto/surface/parallel/duet/distribution asks done in the tree, uncommitted (a commit was refused: not asked this round). Concerns for separate commits: pareto front join (views hunk _pareto, scatter join_label); white surface (palettes, style [colours]); parallel reach + lines first (axes.py, views _parallel, style comment, test_views); duet marks (grid top_inset/mark_room/mark_follow, compose corner legend/repeat ratios/facets marks legend, fit _narrow, views cell_rules/pairs fix, duets.py matrix best_point, schema, stamps); distribution (steps threshold_styles/legend, compose rows/width/legend_once/title wrap, views, schema, stamps). style.toml's `best = 12` is not this session's: leave it unstaged. Tests: targeted 218 + docs/stamps pass but I4.
