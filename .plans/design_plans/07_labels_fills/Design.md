# 07 · Design spec

## Today, in the code

- **Titles in Paint** (`src/Apps/Paint/Draw.hh`): `page.title`, `page.titleLeft`, `page.titleRight`. The top margin grows by the corner line's height and the main title's (`:566-570`). They are drawn in NDC over the frame's top edge (`:699-705`): the corners on the edge, the main title above them.
- **Titles in mpl** (`framework/plot/mpl/backend.py:588-590`): the same three keys, with `titled` at `:134` growing the page.
- **Schema:** `[plot.title]`, `[plot.title_left]`, `[plot.title_right]` (`framework/schema/run.toml:984, 993, 1001`). `[configuration.title]` (`:287`) is a configuration's own, and a different key.
- **Bands:** Paint's envelope at alpha 0.3 (`Draw.hh:278`), the error band at 0.25 (`:295`); mpl's error band and envelope at 0.2 (`backend.py:494, 524`).
- **The right edge:** an `out-right` legend widens the right margin (`Draw.hh:584-589`); `page.margins.right` is 0.032 of the page.

## P1 · The alphas

- Style keys `curves.band_alpha` and `curves.fill_alpha`, default 0.25, in the style schema (the file `settings-style` is generated from; the implementer finds it beside `curves.errors`).
- Paint: `SetFillColorAlpha(colourIndex, st.bandAlpha)` at both sites. The style struct (`Page.hh`) gains `bandAlpha` and `fillAlpha`, read from the page document.
- mpl: `alpha=style["band_alpha"]` at both sites. Both keys are added to the keys mpl honours (`framework/plot/mpl/backend.toml`).
- One commit, which changes existing pages: mpl's reference PNGs (`tests/golden/` or wherever the 104 live) are regenerated in it, and the commit says why.

## P2 · `fill`

- Style keys `curves.fill` (`none | zero | axis`) and `curves.fill_colour`. On a look (`sweep.check_curve_style`, `sweep.py:176-200`, which accepts `colour`, `line`, `width` today), the three keys `fill`, `fill_alpha` and `fill_colour` are added, with the same checks.
- The page document carries them per curve, in the curve's `style` (`plot.py:968`).
- **Paint:** for a curve with a fill, a `TGraph` of the step outline closed to y = 0 or to the frame's y minimum, filled with `SetFillColorAlpha`, drawn `"F"` before the curve's own line. A voided bin breaks the outline into pieces.
- **mpl:** `ax.fill_between(edges, y, base, step="pre", color=…, alpha=…, linewidth=0)`, where `base` is 0 or `ax.get_ylim()[0]` after the limits are set, drawn at a `zorder` below the lines.
- **Plan-time refusal:** `fill = "zero"` with `logy` (the page's key) is refused in the plot stage's page check, naming the page.
- **Legend:** Paint `TLegend::AddEntry(…, "lf")`; mpl a `Patch` handle beside the line.

## P3 · `fill_between`

- A page key (so `[plot]`, a set or a figure may hold it): a list of `{from, to, colour, alpha, label}`, where `from` and `to` are curve filters, as `reference` is.
- **Resolved when the page is built** (`plot.py`, where `reference` finds its curve): each filter must match exactly one curve of the page. Their binnings must be equal, or it is refused naming the first edge that differs (the check a merge does; the implementer reuses it).
- **Page document:** `"fill_between": [{"from": <curve index>, "to": <curve index>, "colour": …, "alpha": …, "label": …}]`.
- **Paint:** a `TGraph` polygon from `from`'s upper edge to `to`'s, reversed, drawn `"F"` before the lines, in the main frame and, divided by the reference, in the ratio pad (as the envelope is, `Draw.hh:669`).
- **mpl:** `fill_between(edges, a, b, step="pre")` in both axes.

## P4 · `[plot.titles]`

- **Schema:** `[plot.titles]` with seven string keys; a set's and a figure's `titles` merge over it key by key, as page keys do (the merge that `title` uses today). `[plot.style.text] side`, a float, 9.0.
- **Refusal of the old keys:** `title`, `title_left` and `title_right` in `[plot]`, `[plot.sets.*]` or `[plot.figures.*]` are refused when a config is read, naming the new key and `heimdall migrate`. They are never refused under `[cfgs.*]`.
- **`heimdall migrate`** (`framework/runner/migrate.py`): a rule rewriting the three page keys into a `titles` table, at the same level. A test checks that `cfgs.<x>.title` is untouched.
- **On read** (`plotdoc.load`): an older document's `title`, `title_left`, `title_right` become `titles.top_center`, `top_left`, `top_right`, as V282 did for `[score]`.
- **The page document** for Paint: `titles = {top_left, top_center, top_right, right_up, right_middle, right_bottom, right_ratio}`. Paint's `Page` reads it. `titleLeft`, `titleRight` and `title` become its first three entries.
- **Paint's right slots:** `TLatex` with `SetTextAngle(270)` and `SetTextAlign` set so the text hangs from its anchor: `right_up` at the frame's top, `right_middle` at its middle, `right_bottom` at its bottom, `right_ratio` at the ratio pad's middle. Their x is past the right axis's labels, and past an `out-right` legend's box. The right margin grows by the slot's text height (`side × look.px`) plus a gap, as the top margin does at `:566-570`.
- **mpl's right slots:** `fig.text(x, y, t, rotation=270, va=…, ha="left")` in figure coordinates, with the right margin grown as for an outside legend.
- **Heat map:** a right slot is refused in the heat map's page check.

## What this does not touch

Statistics; identities; Paint's other drawing; `[configuration.title]`.

## Overlaps

I-97 (weight variations as a band): it uses `band_alpha`. I-47 (Paint's line widths), I-48.
