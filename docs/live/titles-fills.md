---
id: live-titles-fills
summary: a band's and a fill's opacity, curves.band_alpha and curves.fill_alpha, one default in both backends; a curve's fill, curves.fill and a look's fill keys
affects: plots-style, plots-curves, settings-style, settings-plot, plot-backends
---

**Now holds:** the style's `[curves]` has `band_alpha` and `fill_alpha`, each from 0 to 1, both 0.25 in `src/Apps/Paint/base.toml`. Paint refuses a value outside that range (`[style].curves.band_alpha must be from 0 to 1`). Every band is drawn at `band_alpha`, in both backends: a curve's envelope (its band members, a merge's band) and `errors = "band"` in Paint; the envelope in mpl's frame and in its ratio pad. `fill_alpha` is read and checked; nothing draws a fill yet. The mpl backend honours both keys, so a page for `backend = "mpl"` may set them.

A curve's fill is `curves.fill` in the style (`none`, the default; `zero`, down to y = 0; `axis`, down to the frame's bottom), and a look may set its own: a look's keys are `colour`, `line`, `width`, `fill`, `fill_alpha` (0 to 1) and `fill_colour` (a colour; the curve's own when left out), wherever a look is written (`[quantity].styles`, `[plot.looks]`, a set's curves filter). They reach the page document in the curve's `style`. A page with `logy` and a curve whose fill is `zero` is refused when its document is written: `<page>: fill = "zero" needs a linear y axis: "axis" fills to the frame's bottom`, the curve named in `where`.

EPS has no transparency: ROOT's PostScript writes none, so a band or fill is drawn opaque there, hiding what is under it. Use pdf, png or svg for a page with bands.

**No longer holds:** Paint draws an envelope at 0.3 and an `errors = "band"` band at 0.25; mpl draws its bands at 0.2. Every page with a band changed when this came in; a page without one did not.

**Decisions:**
- **V364** One opacity for every band, `curves.band_alpha`, 0.25 in both backends: the two had drawn the same band three ways.
- **V365** A fill is a look's, beside its line: one value's curves may be filled and others not, and the style's `curves.fill` is every curve's default.
- **V366** `fill = "zero"` on a log y axis is refused, not drawn to the frame's bottom: y = 0 is not on the axis, and `axis` says what is meant.

**Stable pages need:** [plots-style](../stable/guide/plots-style.md): `band_alpha` and `fill_alpha` in `[curves]`, and the EPS note; [plot-backends](../stable/internals/plot-backends.md): `curves.band_alpha` and `curves.fill_alpha` among the keys that carry over to mpl; [plots-curves](../stable/guide/plots-curves.md): a look's fill keys; [settings-style](../reference/settings/style.md) and [settings-plot](../reference/settings/plot.md) are generated.
