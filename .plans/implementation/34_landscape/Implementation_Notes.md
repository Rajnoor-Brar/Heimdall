# Implementation Notes

Each decision made off the plan: its date, step, why and where.

- **2026-12-02, P7c.1, the axes' numbers.** The ranking's values are tags (`statstable.point_values`). A landscape needs numbers, so `statstable.quantity_numbers` reads each point's `value` from the run's `plot.toml`. A quantity with any value that is not a number sits at its values' places, 0, 1, …, its ticks labelled by the tags.
- **2026-12-02, P7c.1, which points.** The map takes the ranked points (a rank and a finite loss). The vetoed are drawn apart, as crosses, and never fill a pair. The best is rank 1; the top `best_n` by rank.
- **2026-12-02, P7c.2, the side curves** show each value's lowest loss: the Marginals' untrimmed `best` (the developer's column from round 26), else its pairs' lowest. That is the same profile as the map, so the two agree. The trimmed effect would not.
- **2026-12-02, P7c.2, a log axis is triangulated in log10**, so a log-spaced grid makes even triangles. The colour scale is `viridis_r`, low loss bright, and logarithmic over a factor 100.
- **2026-12-02, P7c.3, the summary.** The document model had no image, so I added `document.Images` with `only = "html"`. The web page shows each landscape linked to its file; `typeset` leaves out any item marked html-only. The PDF names no image file.
- **2026-12-02, P7c.3, defaults.** `write_set`'s `landscape` defaults to false, so a caller that does not ask (the tests, `report`) draws none. `measure` passes `statstable.landscape_wanted(errand)`: `[stats] landscape` (default true) and the bar graphs wanted. The stamp's body always holds `landscape`, so every set is measured again once after this round.
- **2026-12-02, P7c.3, the code hash.** `framework/plot/figures/landscape.py` joins `CODE_FILES`.
- **2026-12-02, P7c.2, a quantity of words** (a tune's name, a PDF set's) has no continuum between its values, so filling between them would invent one. Such a pair is drawn as a square for each pair of values, coloured by its loss, each word in a slot of its own; its marginal shows points with no line between them. The title says why. Found by drawing an α_s × tune landscape, where the fill ran from "x" to "y".
- **2026-12-02, P7c.2, ticks.** The colour bar takes round ticks, not the levels' edges. The marginals drop any loss tick in the quarter nearest the map, where it collided with the map's own labels.
- **2026-12-02, the fast suite's first run** failed 39 stage tests and one colour test. The stage tests' stand-in for `bars.draw` (`_unreported`) mirrors its parameters, so it gains `landscapes=()` with the code that needs it. The best's star was filled `#ffffff`, a colour written in code; it is now the report palette's `SURFACE`. Rerun, only the known failures remain.
