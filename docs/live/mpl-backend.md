---
id: live-mpl-backend
summary: The mpl backend drawn from the page document and base.toml; mkhtml's look the default in both backends; one key one meaning; palettes.
affects: plots, plot-backends, plots-style, plots-curves, errand-file
issue: I-162, I-47
---

# The mpl backend from the page (live)

## Now holds

- One style merge: `plot.style_of(*layers, base=None)` is `src/Apps/Paint/base.toml` with each layer over it, key by key, in Paint's order (the house's `style.toml`, `[plot].root_style`'s file, `[plot.style]`, the figure's style). Every page's `Page.style`, which the mpl backend draws from, is `style_of` of the layers, and equals what `Paint.exe PAGE --dump-style` prints for that page (`test_each_pages_style_is_what_paint_merges`, slow).

- The mpl backend draws from the page document and `Page.style`, with matplotlib's own calls: `page.size` and `page.dpi` (the figure), `page.font`, `page.margins` (the frames' place), `text.*`, `curves.*` (a curve's own colour, line and width, else the palette in turn; `errors` as bars, a band or none), `data.*` (the reference's colour, marker, size and x bars), `axes.*` (ticks inward on every side asked, half-length minor ticks, the titles at their axes' ends), `legend.*` (corner, inset, spacing, symbol and gap), `ratio.*` (heights, gap, Paint's window, ROOT's divisions, decimals). The axes' ranges are Paint's (`transforms.axis_limits`), an axis left to the tool where the page leaves it. The ratio pad's numbers are YODA's (`reshape`, `safeDiv`), unchanged to 7 digits.
- `validate` refuses only what matplotlib cannot draw: a curve colour not `#rrggbb`, and a palette entry or `data.colour` not `#rrggbb` or a bare ROOT name (`kBlack`). Every style key and `[plot].root_style` are read.
- mkhtml's look is to be the default in both backends, and Paint is to follow it (the developer, 2026-11-23); today's Paint look is to be the preset `heimdall:root`. Not yet drawn: round 08 P1.3–P1.5.

## No longer holds

- The mpl backend draws mkhtml's look through rivet's `.plot` reader and the calls of mkhtml's script, honouring only some style keys (`backend.toml`'s `honoured`, `OWN`), and refuses `[plot].root_style` (plot-backends, plots-style).

## Decisions

## Stable pages need

- plot-backends: the `mpl` paragraph (`.plot` files, `get_plot_configs`, `backend.toml`) becomes the page-document backend above.
- plots-style, plots, errand-file: wherever they say mpl keeps mkhtml's look or refuses a style key (`grep -rn "mkhtml" docs/stable`).
