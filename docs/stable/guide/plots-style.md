---
id: plots-style
summary: how a page's look is layered, a style file, legends outside the frame, and seeing the merged style
code: src/Apps/Paint/base.toml, framework/runner/plot.py
---

# The style

Every page, in both backends, starts from `src/Apps/Paint/base.toml`: rivet-mkhtml's look, its numbers YODA's `default.mplstyle`'s, each with its source. One merge, `plot.style_of`, gives a page's style, and it is what `Paint.exe PAGE --dump-style` prints; a key means the same in each backend. Its tables are `[plot]`'s, at the same paths: `output`, `text`, `axes` (with `axes.x`, `axes.y`, `axes.z`), `curves`, `data`, `ratio`, `legend`, `heat`. A key base.toml holds is a look key; the same table's other keys are Heimdall's (`curves.band`, `ratio.show`, `axes.x.range`). Every look key: [style settings](../../reference/settings/style.md). Over base.toml, key by key:

1. Himinbjorg's `style.toml`: every study on this machine;
2. the work dir's `style.toml`;
3. `[plot].style_file`: a style file beside the errand file;
4. `[plot]`'s own look keys;
5. a set's, then a figure's, for their pages.

Each layer names only what it changes, in base.toml's tables. A style file holds look keys alone. A work dir's `latex.toml` adds its own macros over `framework/schema/latex.toml`.

```toml
# configs/Demo/talk.toml       (style_file = "talk")
[text]
title  = 12.0             # points
legend = 9.0
[legend]
position = "top-left"     # "auto" (the default: mkhtml's rule, one of nine places), a corner, "best", or [x, y]: its top-right corner, in fractions of the frame
[curves]
errors = "band"           # bars (the default), band or none
band_alpha = 0.25         # every band's opacity, both backends
fill = "zero"             # every curve filled down to y = 0 (none, zero, axis); a look may set its own
fill_alpha = 0.25
```

**The default look** (every key and its default: the style settings above):

- **Text** in Palatino (`output.font = "palatino"`): mpl draws TeX Gyre Pagella, else P052 or Palatino, without LaTeX; Paint draws Pagella in ROOT's serif slots, and has Ghostscript embed the machine's Palatino in a PDF or EPS. Without Pagella or `gs` a page keeps Times, with one warning.
- **Curves:** a curve without its own colour takes the palette's next (`distinct`), and `curves.lines`' next style each time the palette wraps; `curves.x_bars` spans each error bar across its bin. A colour is `#rrggbb` or `#rrggbbaa`; a marker a name from `src/Apps/Paint/markers.toml`.
- **Widths** are points in every format (`curves.width` 0.8, `axes.frame_width` 0.6 for the frame, axis lines and ticks).
- **Text clears the lines:** each pad's y title stands just clear of its own tick labels (`axes.title_offset`'s y 0; a number sets a fixed offset); the ratio pad's title is centred on its pad; the legend sits 12 pt in from its corner, clear of the 9 pt ticks; with the pads joined (`ratio.gap = 0`) the main pad's lowest y label is left out when the ratio's top label stands within its height. The top titles are anchored to the frame.
- **The legend's place** is `auto`: mkhtml's rule over the reference on the drawn axes, a corner, a side's middle or the centre. `best` is the named corner covering the fewest drawn points. Paint chooses either with the ranges, writes it to `<PAGE>.ranges.json` as `legend`, and mpl draws that place.

`heimdall:root` (`framework/presets/root.toml`, after `heimdall:default` in `[config] presets`) gives back Paint's look before mkhtml's: serif, its margins, sizes and ticks, one line style, no x bars, the legend top-right. A config's own look keys win.

**Every colour drawn is data** in `framework/plot/palettes.toml`, read by one loader (`runner.palettes.load`): `[palettes]` (`distinct`, the default: Okabe–Ito's strongest, then Tol's darker, 12; `rainbow`, 12; `similar`, 7, one hue light to dark, for an ordered scan; `mkhtml` and `paint`, rivet-mkhtml's five), `[grid]` (the grid's lines), `[report]` (the report's colours, `#rrggbb` only) and `[terminal]` (the house's states and counts). `tests/runner/test_palettes.py` keeps each palette's contrast on white, its ΔE, and its ΔE under deuteranopia as floors, and finds no colour literal in the code.

**The page and its axes**, in both backends:

- `output.background` (`"#ffffff"`) fills the page: `"#rrggbbaa"` translucent, `"none"` not at all; the frame and pads are never filled, so it shows through them. A PNG keeps the alpha.
- `output.aspect` (`"auto"`): a number is the main frame's height over its width, with `output.size = [width, "auto"]`, the page as tall as that frame, its margins and a ratio pad need. Either without the other is refused.
- `axes.x.ticks`, `axes.y.ticks` (`"auto"`, each tool's own; a whole N): at most N labelled ticks at ROOT's step (the smallest 1, 2 or 5 × 10^k), 5 minor between. A log axis keeps its decades; the ratio pad's y is `ratio.divisions`'.
- `axes.grid` (`"none"`, `"major"`, `"both"`): lines across every frame at the ticks, under the curves. Under `"auto"` ticks the backends' grids differ as their ticks do.
- `axes.x.scale`, `axes.y.scale`, `axes.z.scale` (`"auto"`: the `.plot`'s own `LogX`, `LogY`, `LogZ`), else `"linear"`, `"log"`, and for x and y `"symlog"` (linear within ± `axes.symlog_linear`, 1.0, base-10 logarithmic past it) or `"logit"` (log10(v / (1 − v)), for values inside (0, 1)). A value outside (0, 1) on logit is not drawn; there mpl drops a whole error bar where Paint draws the half inside, and labels fewer ticks: signatures of the tools. `[plot] logx`, `logy`, `logz` are gone. A metric figure's page stays linear.

Fills are drawn first, under the data, every band and every line, each per run of finite bins (a voided bin is a gap); the ratio pad has none. In the legend a filled curve shows its line over a box of its fill. **EPS has no transparency:** ROOT's PostScript draws a band or fill opaque, hiding what is under it, so use pdf, png or svg for pages with bands.

## Outside the frame

```toml
[plot.legend]
position = "out-right"     # out-right, out-left: a column beside the frame; out-top, out-bottom: as many columns as fit

[plot.ratio]
gap = 6.0                  # points between the main frame and the ratio's (0: joined)
```

Paint keeps the page's size and shrinks the frame; `mpl` keeps the frame and grows the page. A long legend beside the frame takes much of a small page, so a wider `output.size` helps.

## A page's text

`titles` (`[plot.titles]`, a set's or a figure's `titles`, laid over slot by slot) holds seven slots, each LaTeX text:

| Slot | Drawn |
|---|---|
| `top_left`, `top_center`, `top_right` | above the frame; `top_center` is the `.plot`'s Title when none sets it |
| `right_up`, `right_middle`, `right_bottom` | read downwards in a column beside the frame's right edge, past an out-right legend, at its top, middle and bottom |
| `right_ratio` | beside the ratio pad's middle; nothing without one |

Their size is `text.side`. A right slot widens Paint's right margin (the frame narrows) and grows mpl's page. A heat map has no right slots: its colour scale is there. A configuration's own `title` (the Run's header) is another key.

## Checking

- An unknown key, or a value of another kind, is refused at plan time with the nearest spelling.
- `$HEIMDALL_APPS/Paint.exe <page>.toml --dump-style` prints a page's whole style; page documents are in `.cache/<A>/plots/<E>/<R>/<set>/`.
- Denser or sparser ratio ticks: `ratio = { divisions = 508 }`.
- How mpl draws the same look: [plot-backends](../internals/plot-backends.md).

Paint's command line: `Paint.exe PAGE.toml…`, with `--dump-style`, `--dump-ranges`, `--dump-ratio`, `--ranges`, `--ranges-only`: [paint](../internals/paint.md).
