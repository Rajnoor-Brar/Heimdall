---
id: live-titles-fills
summary: band and fill opacity (curves.band_alpha, fill_alpha); a curve's fill (curves.fill, a look's fill keys); fill_between, shading between two curves
affects: plots-style, plots-curves, settings-style, settings-plot, plot-backends
---

**Now holds:** the style's `[curves]` has `band_alpha` and `fill_alpha`, each from 0 to 1, both 0.25 in `src/Apps/Paint/base.toml`. Paint refuses a value outside that range (`[style].curves.band_alpha must be from 0 to 1`). Every band is drawn at `band_alpha`, in both backends: a curve's envelope (its band members, a merge's band) and `errors = "band"` in Paint; the envelope in mpl's frame and in its ratio pad. The mpl backend honours both keys, and `curves.fill`, so a page for `backend = "mpl"` may set them; a look's `fill_colour` is `#rrggbb` there, as its `colour` is.

A curve's fill is `curves.fill` in the style (`none`, the default; `zero`, down to y = 0; `axis`, down to the frame's bottom), and a look may set its own: a look's keys are `colour`, `line`, `width`, `fill`, `fill_alpha` (0 to 1) and `fill_colour` (a colour; the curve's own when left out), wherever a look is written (`[quantity].styles`, `[plot.looks]`, a set's curves filter). They reach the page document in the curve's `style`. A page with `logy` and a curve whose fill is `zero` is refused when its document is written: `<page>: fill = "zero" needs a linear y axis: "axis" fills to the frame's bottom`, the curve named in `where`; Paint refuses such a page too.

Both backends draw a fill alike: per run of finite bins, the curve's steps closed down to y = 0 (`zero`) or to the frame's bottom (`axis`), in `fill_colour` at `fill_alpha`; a voided bin is a gap; on a log axis a bin below the frame fills nothing. Every curve's fill is drawn first, in curve order, under the data, every band and every line; then each curve as before, its band then its line. The ratio pad has no fills. In the legend a filled curve shows its line over a box of its fill. A fill changes no statistic: what Paint measures is the curve's numbers.

`fill_between`, a page key (`[plot]`, a set's, a figure's: the most specific list wins whole), shades between two curves of each page: a list of `{ from, to, colour, alpha, label }`, `from` and `to` curve filters as a set's `reference` is. It is checked at plan time (its keys, the filters' quantities and tags, `colour` a colour and `#rrggbb` when the mpl backend draws, `alpha` from 0 to 1, `label` text), and resolved as each page's document is written (`plot.fill_between_of`): each filter must match exactly one curve of the page, or the page is refused (`<page>: fill_between[k].from matches 2 curve(s) of the page, not one`); the two curves' bins, read from their YODAs (`hepfiles.edges`), must be equal, or it is refused naming the first edge that differs, by the check a merge makes (`hepfiles.first_difference`). The page document holds `fill_between = [{ from = <curve index>, to = <curve index>, colour, alpha, label }]`, the label filled as page text.

EPS has no transparency: ROOT's PostScript writes none, so a band or fill is drawn opaque there, hiding what is under it. Use pdf, png or svg for a page with bands.

**No longer holds:** Paint draws an envelope at 0.3 and an `errors = "band"` band at 0.25; mpl draws its bands at 0.2. Every page with a band changed when this came in; a page without one did not.

**Decisions:**
- **V364** One opacity for every band, `curves.band_alpha`, 0.25 in both backends: the two had drawn the same band three ways.
- **V365** A fill is a look's, beside its line: one value's curves may be filled and others not, and the style's `curves.fill` is every curve's default.
- **V366** `fill = "zero"` on a log y axis is refused, not drawn to the frame's bottom: y = 0 is not on the axis, and `axis` says what is meant.
- **V367** The fills go under all else, before the data: a curve's band and line keep the order they had, so a page without a fill is drawn as it was.
- **V368** `fill_between`'s curves are found per page, not per set: its filters name values, and a page holds the curves its set gives it; a filter matching no curve or two is the page's error, never skipped.

**Stable pages need:** [plots-style](../stable/guide/plots-style.md): `band_alpha`, `fill` and `fill_alpha` in `[curves]`, how a fill is drawn, and the EPS note; [plot-backends](../stable/internals/plot-backends.md): `curves.band_alpha`, `curves.fill_alpha` and `curves.fill` among the keys that carry over to mpl, and the fill drawn alike; [plots-curves](../stable/guide/plots-curves.md): a look's fill keys; [settings-style](../reference/settings/style.md) and [settings-plot](../reference/settings/plot.md) are generated.
