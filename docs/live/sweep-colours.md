---
id: live-sweep-colours
summary: a sweep's curves coloured by its value from a colour map, with a colour bar in place of their legend entries
affects: plots-style, plot-backends, plots-curves
issue: none
---

# Sweep colours (live)

## Now holds

- **Colour by a quantity's value** (round 33 P7b.1, R1): three keys in base.toml's `[curves]`.
  - `colour_by = "auto"` (the default) colours a page whose curves are each one value of the one quantity varying over them, when there are more than `colour_by_after = 8` of them.
  - `colour_by = "<quantity>"` colours by that quantity on every page, for any count. A name of no quantity of the run is refused.
  - `colour_by = false` keeps the palette, as before.
  - `colormap = "viridis"`: any matplotlib colour map. A name matplotlib does not know is refused.
- **The colours:** each curve takes the colour map at its value. The scale is linear over the values, or logarithmic when they are numbers, all above 0, spanning more than a factor 100. A quantity whose values are not numbers (a PDF set's name) is coloured by each value's place in the quantity. Every curve takes `curves.lines`' first style. The data keep their own look.
- **The page's document:** `plot_pages.sweep_of` writes `page.sweep` (`quantity`, `auto`, `numeric`, `values`, `labels`) only on a page it colours. Pages of 8 curves or fewer keep their documents and their bytes. The drawing reads the style again: `colour_by = false`, or a sweep `"auto"` chose with `colour_by_after` curves or fewer, draws the palette.
- **The colour bar** (P7b.2): vertical, `text.side` points right of the main frame (past an out-right legend), as tall as the frame and a twentieth of its width. Its title is the quantity's name. With 12 values or fewer, or values that are not numbers, it has a tick at each value, labelled as the legend would label it. Otherwise it has the locator's ticks. The right titles stand past it.
- **The legend** keeps the data, any `fill_between` box and the fits. The curves leave it. The palette's "served again" warning is not given on a coloured page.

## Decisions

- **V503** Round 33's choices: the three keys are look keys in base.toml's `[curves]`; `plot_pages.sweep_of` decides at paging and the drawing reads the style again; on a coloured page every curve takes the map's colour, even one `styles` colours; words are coloured by their place; any matplotlib colour map is taken; the bar's title is the quantity's name; `colour_by = "auto"` past 8 curves is the default. Gave up: the default `false`.

## Stable pages need

- `plots-style`: `curves.colour_by`, `colour_by_after` and `colormap`.
- `plots-curves`: which pages "auto" colours, and the colour bar in place of the curves' entries.
- `plot-backends`: `_sweep_of`, `_sweep_scale`, `_pens`' sweep and `_colour_bar`; `_right`'s `beside`.
