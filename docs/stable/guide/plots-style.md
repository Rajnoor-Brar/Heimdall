---
id: plots-style
summary: how a page's look is layered, a style file, legends outside the frame, and seeing the merged style
code: src/Apps/Paint/base.toml, framework/runner/plot.py
---

# The style

Every ROOT page starts from `src/Apps/Paint/base.toml`: rivet-mkhtml's look. Its tables are `[plot]`'s, at the same paths: `output`, `text`, `axes` (with `axes.x`, `axes.y`, `axes.z`), `curves`, `data`, `ratio`, `legend`, `heat`. A key base.toml holds is a look key; the same table's other keys are Heimdall's (`curves.band`, `ratio.show`, `axes.x.range`). Every look key: [style settings](../../reference/settings/style.md). Over base.toml, key by key:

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
position = "top-left"     # a corner, "best", or [x, y]: its top-right corner, in fractions of the frame
[curves]
errors = "band"          # in Paint; mpl draws bars
band_alpha = 0.25         # every band's opacity, both backends
fill = "zero"             # every curve filled down to y = 0 (none, zero, axis); a look may set its own
fill_alpha = 0.25
```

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
- The other backends honour only part of this: [plot-backends](../internals/plot-backends.md).

Paint's command line: `Paint.exe PAGE.toml…`, with `--dump-style`, `--dump-ranges`, `--ranges`, `--ranges-only`: [paint](../internals/paint.md).
