---
id: live-fills
summary: a fill, a shading between curves and a band drawn alike: solid, outline, hatch or solid under hatch; a hatch's own colour, alpha and width
affects: plots-curves, plots-style, decisions-drawing
issue: none
code: framework/plot/mpl/backend.py, framework/runner/sweep_sets.py, framework/runner/plot_style.py, framework/plot/style/base.toml, framework/schema/look.toml
---

# Fills, shading and bands (live)

## Now holds

- **One grammar, three places** (round 47): a curve's fill (`fill_style`), a `curves.between` entry (`fill_style`) and every band (`[plot.curves] band_style`: `errors = "band"`, an envelope, a fit's band) are drawn by one helper (`backend._looks`, `_shade`): `solid`, `outline` (its edge alone), `hatch:<pattern>` (matplotlib's marks `/ \ | - + x o O . *`, repeated for density) or `solid+hatch:<pattern>` (the solid, then the hatch over it). Checked by `sweep_sets.fill_style_ok`.
- **A hatch's own look:** `hatch_colour` (the fill's colour when left out), `hatch_alpha` (else the hatch colour's own `aa` when it is given with one, else the curve line's alpha, as a hatch was drawn before) and `hatch_width` (points; else `[plot.curves] hatch_width`, 1.0, matplotlib's own, so no page drawn before moves). A curve style (`[quantity].styles`, `[point.style]`) and a `curves.between` entry take all three; `[plot.curves]` takes `hatch_width`. A band's hatch is in its curve's colour at its line's alpha; its solid at `band_alpha`.
- **The legend's box** is drawn as the fill is: two layers overlaid for `solid+hatch`, the hatch at its width (`backend._handlers`: matplotlib's copy of a patch leaves the hatch width out).

```toml
[plot.curves]
band_style  = "solid+hatch:x"
hatch_width = 0.6
between     = [{ from = { scale = "up" }, to = { scale = "down" }, colour = "#888888", fill_style = "hatch:\\\\", label = "scale" }]

[quantities.pdf]
styles = [{ colour = "#1f77b4", fill = "zero", fill_style = "solid+hatch://", hatch_colour = "#000000", hatch_alpha = 0.5 }, {}]
```

## Decisions

- **V554** A fill, a shading between curves and a band share one style grammar and one drawing helper, with a hatch's colour, alpha and width its own keys, each falling back to what was drawn before. Gave up: a hatch look table (`hatch = { colour, alpha, width }`), unlike the flat `fill_*` keys beside it.

## Stable pages need

- `plots-curves`: a look's `hatch_colour`, `hatch_alpha`, `hatch_width`; `fill_style`'s `solid+hatch:<pattern>`; a `curves.between` entry's `fill_style` and hatch; bands' `band_style`.
- `plots-style`: `curves.hatch_width`, `curves.band_style` (generated from base.toml).
