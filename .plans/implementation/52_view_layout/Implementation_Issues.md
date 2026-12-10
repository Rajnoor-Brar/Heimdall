# Implementation issues · round 52

- **I5 (2026-12-08, P3):** duet `lepton_process-lepton_process_processtype` says `text clipped: "lepton_process_processtype"` (its main's y label), yet after a full draw that label lies inside the figure (x0 = 4 px). Likely `fit.clipped` measuring after one `draw_without_rendering` while the constrained layout still moves the label. Harmless (a false note); to check with a second layout pass before measuring.
- **I6 (2026-12-09, the developer's density check, a real study's 480-point set copied to forge/scratch/round52/density):** the duet family outgrows A4 at many values: square cells make a duet with 8 values 11.6–16 in tall, duet_matrix up to 21 in, duet_slices up to 27 in, against 9.2 in printable. Needs: cells give up `aspect` past the page's height, and the matrix and slices paged by height.
- **I7 (same check):** pareto at 480 points draws 17 fronts, each a legend entry and a recycled marker; later fronts want folding into one class ("later fronts").
- **I8 (same check):** parallel's split nodes page (`nodes = "axes"`) names values beside each axis, so long names (PDF labels) run into the next axis's names.
- **I9 (same check):** a contour's colour bar prints its level bounds to 4 decimals (1.7293); and a duet drawn as a contour needs its tags as their numbers (the plot document's `value`), which no preparer does: no view offers a contour duet. A contour duet_matrix at 10 facets a row is unreadable.
- **I10 (same check):** duet_slices at 480 points took over 10 minutes to draw (10 pairs × 12 observables × pages).
- **I11 (same check):** the set measured before round 50 names a stratum `cell`; views refuse it (KeyError 'stratum'). Its tables need measuring again (the developer's order) before its views draw.
