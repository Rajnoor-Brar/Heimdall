# 07 · Functional spec

## 1 · Seven title slots

```toml
[plot.titles]                    # every page; a set's [plot.sets.<s>.titles] and a figure's override, key by key
top_left     = "{cell}"
top_center   = "Inclusive jets"
top_right    = "$\sqrt{s}$ = 318 GeV"
right_up     = "Heimdall"
right_middle = ""
right_bottom = "{q:pdf}"
right_ratio  = "ratio to data"   # beside the ratio pad; unused on a page without one

[plot.style.text]
side = 9.0                       # points: the four right slots (new); corner and page_title as today
```

```
              top_center
 top_left                          top_right
 ┌──────────────────────────────┐  r
 │                              │  i  right_up      (text runs downward,
 │          main frame          │  g  right_middle   turned 270°)
 │                              │  h  right_bottom
 ├──────────────────────────────┤
 │          ratio pad           │     right_ratio
 └──────────────────────────────┘
```

- Each slot takes the same text as today's titles: LaTeX in ROOT's subset, `{cell}`, `{q:<quantity>}`.
- **The right slots** are turned 270°, so they read top to bottom. They sit outside a right axis's tick labels, and outside an `out-right` legend. The right margin grows to hold them, as the top does for titles.
- **The bottom and left edges** stay the axis labels'.
- **Refused:** a right slot on a heat map (its colour scale is on the right).
- **The old keys**, in a config: `title = "…"` is refused with `title is now titles.top_center`; hint `heimdall migrate <A>/<E> rewrites it`. The same for `title_left` → `titles.top_left` and `title_right` → `titles.top_right`, in `[plot]`, a set or a figure. A configuration's own `title` (`[cfgs.<x>] title`) is a different key and is untouched.
- **An older Run's plot document** with `title` draws as before: the keys are mapped on read.

## 2 · Fills and bands

```toml
[plot.style.curves]                 # every curve of these pages
errors     = "band"                 # as today: bars | band | none
band_alpha = 0.25                   # every band: errors, an envelope ([plot] band), a merge's (new)
fill       = "none"                 # none | zero | axis (new)
fill_alpha = 0.25                   # (new)

[plot.looks.pdf]                    # one value's look, everywhere
NNPDF23lo = { colour = "#0067A5", fill = "zero", fill_alpha = 0.15, fill_colour = "#99c2e0" }

[plot.sets.scales]                  # a page directive, in a set or a figure
fill_between = [
  { from = { scale = "up" }, to = { scale = "down" }, colour = "#888888", alpha = 0.2, label = "scale" },
]
```

| Key | Does | Refused when |
|---|---|---|
| `fill = "zero"` | fills between the curve and y = 0 | the y axis is log: `fill = "zero" needs a linear y axis: "axis" fills to the frame's bottom` |
| `fill = "axis"` | fills between the curve and the frame's bottom edge | never |
| `fill_colour` | the fill's colour; the curve's own when left out | not a colour |
| `fill_alpha`, `band_alpha` | 0 (clear) to 1 (opaque) | outside [0, 1] |
| `fill_between` | fills between the two curves the filters name, on each page of the set | a filter matches no curve, or two; the two curves' binnings differ (naming the first edge) |

- A curve may have a band and a fill. The fill is drawn first, then the band, then the line.
- Fills are drawn in curve order, under every line.
- An empty (voided) bin leaves a gap in a fill.
- The legend: a filled curve shows its line over a box; a `fill_between` with a `label` shows a box.
- The ratio pad: `fill_between` is drawn there too; a fill to zero or to the axis is not.
- Statistics: no number changes, and no row is added.
- The same keys are accepted wherever a look is: a quantity point's `style`, `[plot.looks]`, a set's curves filter.

**Done when.** One page each of fill to zero, fill to the axis, between two curves, and the error band, each with a set alpha and colour, drawn by root and by mpl, and the two agree on what is shaded. A page that sets none of the keys is byte for byte what it was after the alpha commit. A page with all seven slots shows each where named, in both backends, and no text is cut at the page's edge.
