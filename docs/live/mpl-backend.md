---
id: live-mpl-backend
summary: The mpl backend drawn from the page document and base.toml, one key one meaning in both backends, palettes.
affects: plots, plot-backends, plots-style, plots-curves, errand-file
issue: I-162, I-47
---

# The mpl backend from the page (live)

## Now holds

- One style merge: `plot.style_of(*layers, base=None)` is `src/Apps/Paint/base.toml` with each layer over it, key by key, in Paint's order (the house's `style.toml`, `[plot].root_style`'s file, `[plot.style]`, the figure's style). Every page's `Page.style`, which the mpl backend draws from, is `style_of` of the layers, and equals what `Paint.exe PAGE --dump-style` prints for that page (`test_each_pages_style_is_what_paint_merges`, slow).

## No longer holds

## Decisions

## Stable pages need
