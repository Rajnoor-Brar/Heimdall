# Pareto over category pairs (the developer's, 2026-12-09: "Make it")

Source: the developer's question (pareto as many category pairs, or metric pairs) and its answer; decided: category
pairs only (metric pairs: no fronts there, a view of its own if ever).

1. `[pareto] pairs` = "all" (default) | "top" (the two largest mean shares, as before) | [[a, b], …] (category ids);
   `[pareto] overview = true`. Schema, style defaults, CHANGED rows, live doc.
2. `_pareto`: the categories constant over the fronts' points dropped, said in a note (the overview's subtitle);
   pairs ordered by their two mean shares; a page each (`<x>-<y>`, web page: where H), the six-category front
   markers and the pair's own staircase.
3. Overview (alone, overview.pdf; where S, H): a triangle of every pair (repeat over `pairs`), one legend in the empty
   top right (`compose._repeat`: a scatter's legends gathered there).
4. Tests: test_views (pages, skip, top, overview), test_forms (repeat corner legend), stamps; redraw the abhas set.

State 2026-12-09: steps 1–4 built in the tree, uncommitted (commits not asked this round). Tests: targeted 233 pass;
docs + stamps 686 pass, the one failure I4 (rt2yd's page). Also: `fit.clipped` skips an axes switched off (a corner
legend's axes' hidden ticks were said clipped).
