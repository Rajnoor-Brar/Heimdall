---
id: live-pads
summary: pads under the main frame as a list, each against its own reference: a ratio, a difference or a pull
affects: plots-style, plot-backends, plots-curves
issue: none
---

# Pads (live)

## Now holds

- **Pads as a list** (round 30 P5d.1, the developer's item 6, Q12): `[[plot.pads]]` (a figure may set its own list, which replaces [plot]'s). Each entry is a table:
  - `reference`: `"data"` (the default) or a curve's label. `"fit:<label>"` names a fit of the page (round 31): the fit on its curve's bins, its error the ±1σ band's half width.
  - `curves`: the labels of the curves drawn against it. Left out, every curve but the reference.
  - `kind`: `"ratio"` (the default), `"difference"` or `"pull"`.
  - `range = [low, high]`, `height` and `label`: the y range, the pad's part beside the main frame's `ratio.heights[0]`, and its y title.
- **The numbers** (the engine, `PageNumbers.pads`):
  - A ratio divides each curve by the reference on the reference's bins, as the ratio pad does.
  - A difference subtracts the reference, each curve keeping its own error.
  - A pull is (curve − reference) / √(σc² + σr²), with no error of its own. A bin where either is void, or both errors are 0, is void.
  - The reference's own errors are drawn in its pad: the data's points at 1 (a ratio) or 0 (a difference), a curve's band in its colour. A pull pad draws none.
  - The method names each pad: `method["pads"]` lists its kind, reference and curves (numbered from 1). A page without pads has no such entry.
  - A pad against data on a page with none is left out, with a warning. An unknown reference, an unknown curve or an unknown kind is refused.
- **The drawing** (mpl):
  - The pads sit under the main frame in order, sharing its x axis, each `ratio.gap` points from the one above. A pad's height defaults to `ratio.heights[1]`, and with `output.aspect` the page grows by every pad's part.
  - With pads, `ratio.show` draws no ratio pad of its own. Without, it is the one ratio pad it was, drawn as before.
  - Default titles: "MC / Data" or "/ <label>" for a ratio, "− <label>" for a difference, "pull vs <label>" for a pull.
  - Default windows: a ratio's as the ratio pad's (`ratio.range` widened, within `ratio.limits`). A difference's is symmetric about 0 around its curves and the reference's errors. A pull's is symmetric and at least ±3.
  - Every pad is linear; `ratio.scale = "log"` applies to the ratio pad alone. The y ticks are `ratio.ticks`, `ratio.minor` and `ratio.decimals`, the grid `ratio.grid`, and with `ratio.unity` a line at 1 (a ratio) or 0 (a difference or pull).
  - The x title and x tick labels are under the lowest pad alone.
  - `fill_between` shades the main frame only.
- **Edges and marks per pad** (P5d.2): under `axes.edge_labels = "inside"`, each pad's edge labels rest inside it. A pad with its own `range` gets overflow marks past it, as the main frame's `y_range` does, inside the frame where the gap to the next frame is too small.

## Decisions

- **V500** Round 30's choices: a pad of `[[plot.pads]]` is always linear (`ratio.scale = "log"` stays the ratio pad's); a ratio pad's window follows the ratio's rules, a difference's is symmetric about 0, a pull's symmetric and at least ±3; with pads, `ratio.show` draws no pad of its own; `fill_between` and `"drop"` act on the main frame and the ratio pad alone; only a pad with its own `range` gets overflow marks; `[plot.pads]` is a page key, a figure's list replacing [plot]'s. Gave up: a log pad among linear ones.

## Stable pages need

- `plots-curves`: `[[plot.pads]]`, its keys and the default reference.
- `plots-style`: the ratio keys a pad takes (`ratio.heights[1]`, `ratio.gap`, `ratio.ticks`, `ratio.grid`, `ratio.unity`).
- `plot-backends`: `_pad`, `_pad_window` and the frames under the main one (`_axes`' `below`).
