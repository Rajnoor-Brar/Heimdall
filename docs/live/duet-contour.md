---
id: live-duet-contour
summary: a duet's pair drawn as a contour of its values' numbers, [duet] form, levels, best_lines (the developer's, 2026-12-13)
affects: stats-views
issue: none
code: framework/plot/figures/views.py, framework/runner/statstable.py, framework/stats/style.toml
---

# A duet as a contour

## Now holds

- **`[duet] form`** in stats' look: `"grid"` (the default, a cell a stratum) or `"contour"`. Under `"contour"` a pair whose values each have one number in the run's plot document (a point's `value`: a number, not a list, a word or a flag) is drawn at those numbers as a filled contour of its strata's losses (`[duet] cell`'s), the sides' profiles on the same numbers, the marks (★ ○) on their samples; its subtitle reads "the field: each stratum's … loss".
- **`levels`** (12): the contour's filled bands. **`best_lines`** (false): lines at 1.5× and 2× the best loss.
- **A pair stays a grid** when a value of either quantity has no number, or two of its tags share one (a compound quantity's, e.g. pT0Ref with its MPI switch); its subtitle ends "a grid: their values are not one number each". It is never refused.
- **The overview and the duet matrix are grids always:** a contour matrix at 10 facets a row is unreadable (round 52's I9).
- The numbers are `statstable.value_numbers`, given to every view as `Context.numeric` and held in each view's stamp, so a value's number moving draws the views again; the three keys are in `[duet]`, so they draw the duet and the duet matrix again.

## Decisions

- **V603 A duet's contour is the pair's page alone** (2026-12-13, the developer's order to build it): `[duet] form` draws a pair of numbers as a contour, and the overview and the matrix stay grids; a pair without one number a value falls back to the grid and says so, never refused, so one word-valued quantity leaves the other pairs' contours.

## Stable pages need

- stats-views: the duet's `form`, `levels`, `best_lines`, and the grid fallback.
