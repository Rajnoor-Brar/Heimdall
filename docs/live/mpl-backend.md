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
- mkhtml's look is the default (the developer, 2026-11-23). `base.toml`'s numbers are YODA's `default.mplstyle`'s, each with its source: `page.margins` 0.125, 0.032, 0.066, 0.092; `text.legend` and `text.header` 10; `curves.width` 0.8; `data.marker_size` 2.5; `axes.tick_length` 9; `axes.label_offset` 3.5.
- `curves.lines` (default `["solid", "dashed", "dashdot", "dotted"]`): a curve without its own colour takes the palette's next and this list's style, which moves on each time the palette wraps (mkhtml's `LineProperties`: five curves solid, the sixth dashed). A style not in the list is refused. mpl draws it; Paint from round 08 P1.4.
- `curves.x_bars` (default true): a curve's error bars span its bin, in the frame and the ratio pad. mpl draws it; Paint from P1.4.
- mpl draws `page.font = "palatino"` with TeX Gyre Pagella (or the first of P052, Palatino a machine has) for text and math, without LaTeX. It becomes a choice, and the default, with Paint's (P1.4), as `legend.position = "auto"` does.

## No longer holds

- The mpl backend draws mkhtml's look through rivet's `.plot` reader and the calls of mkhtml's script, honouring only some style keys (`backend.toml`'s `honoured`, `OWN`), and refuses `[plot].root_style` (plot-backends, plots-style).

## Decisions

## Stable pages need

- plot-backends: the `mpl` paragraph (`.plot` files, `get_plot_configs`, `backend.toml`) becomes the page-document backend above.
- plots-style, plots, errand-file: wherever they say mpl keeps mkhtml's look or refuses a style key (`grep -rn "mkhtml" docs/stable`).
