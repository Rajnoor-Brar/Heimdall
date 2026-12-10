# P4 · Sensitivity

## P4.1 Its grid readable · S
- **Acceptance:** cells at least `layout.cell_room` so their numbers read at `text.cell`, the figure as tall and wide as that needs up to the page (then the observables split over pages, said); a term's name wrapped at " × " (`pdf ×` / `ptref`), its quantities by their labels; the set's bar above sized to the grid's columns, its axis its own; `bar_gap` between them; numbers printed to 2 significant figures, a share below `sensitivity.least_share` (0.001) printed as "·".
- **Check:** view tests; the reference set's sensitivity drawn (R4).

## Log
- 2026-12-08 built: grid `digits`/`least`, [sensitivity] least_share, terms wrapped at " ×\n", column order the analysis', pages past SENSITIVITY_ROWS = 40 (said by their page names). Cell room: the reference set's 12 × 11 grid fits at the defaults, so no widening code was needed. Drawn p4a.
