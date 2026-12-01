---
id: live-mpl-native
summary: matplotlib in its own terms: no pyplot, a figure of its own per page; the pool's bound tested
affects: plot-backends, plots-summary
issue: none
---

# matplotlib's own terms (live)

## Now holds

- **No pyplot** (round 25 P4.2): a page is drawn on a `matplotlib.figure.Figure` with its own Agg canvas (`mpl/backend.new_figure`), its rcParams set inside an `rc_context` from defaults; a statistics bar page likewise (`bars._page_figure`). Nothing global is made or closed, and `tests/runner/test_mpl_drawing.py` refuses a `matplotlib.pyplot` import in `plot/mpl/` or `bars.py`. The pages' bytes are as before (the copy: 984 pages, the bar graphs' 492 PNGs).
- **The pool's bound is tested** (P4.1, built in round 24, V469): under an affinity of two cores and `[plot] workers` 4, three pages start two workers.

## Stable pages need

- `plot-backends`: the drawer makes its own figures; no pyplot.
