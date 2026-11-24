---
id: live-plot-style-keys
summary: Round 08's style keys in both backends: colours with alpha, markers by name, heat.map, the alphas, page.background and aspect, axes.ticks, grid, scale, palettes.
affects: plots-style, plots-curves, plots-sets, plots-figures
issue: I-48, N8
---

# The style keys both backends draw (live)

The backends themselves are [the mpl backend's live page](mpl-backend.md).

## Now holds

- Every drawn colour is `#rrggbb`, or `#rrggbbaa` with an alpha, whichever backend draws (round 08 P2.5): `curves.palette`'s entries, `data.colour` (`#000000` by default), a quantity's styles' `colour` and `fill_colour`, `[plot.looks]` and a `fill_between` colour. Anything else is refused when the config is read or at plan time, by the key that holds it, with one hint (`sweep.COLOUR`, `check_curve_style`, `plot.check_style`). The mpl backend has no check of its own (`validate` is gone). Its `aa` is an alpha, by the rule below.
- `data.marker` is a name (`"circle"` by default), one of `src/Apps/Paint/markers.toml`'s: `circle`, `square`, `triangle-up`, `triangle-down`, `diamond`, `cross`, `star`, `open-circle`, `open-square`, `open-triangle-up`, each with ROOT's style and matplotlib's marker. Paint (`Style.hh`'s `markerStyle`), the runner (`plot.markers`, which refuses another name) and mpl read that one file.
- Both backends draw heat maps (round 08 P2.4, I-48), in the new style key `heat.map`: `"viridis"` (the default) or `"cividis"`, ROOT's `kViridis` and `kCividis` in Paint, matplotlib's own maps in mpl; ROOT's viridis is the darker at its low end, a signature of the tool. mpl's `_heatmap` draws the member's 2D object from its YODA file (a `Histo2D`'s sum of weights, an `Estimate2D`'s value, as `App_yd2rt` hands Paint), an empty bin blank, log z by `axes.scale.z` below, its z range ROOT's (the bins' least to greatest, 10 % either way if they are one), the colour scale in the right margin, 0.14 of the page wider, titled `z_label`, and `x_range`, `y_range` widened to whole bins. A heat map page Paint fails is drawn by mpl, as a 1D page is.
- Alphas, one rule in both backends (round 08 P2.6). New style keys `curves.alpha` (a curve's line, bars and markers) and `data.alpha` (the reference's points and bars), both 1.0, beside `curves.band_alpha` and `curves.fill_alpha`; a curve's look (`[quantity].styles`, `[plot.looks]`) takes `alpha` too. A drawn thing's alpha is its own key (a look's `alpha` or `fill_alpha`, a `fill_between`'s `alpha`); else the style-wide key where a layer above `base.toml` sets it (the page document's `[style]`, which is exactly those layers); else its colour's `aa` / 255; else `base.toml`'s. So `"#3366FF80"` draws at 0.5 unless a config says otherwise. Paint applies it in `Draw.hh` (`alphaOf`, `Style::sets`, ROOT's `GetColorTransparent`), mpl in `_alpha` over `_given(document["style"])`; the runner hands both the page's layers and resolves nothing itself.
- `page.background` (default `"#ffffff"`) fills the page in both backends: `"#rrggbbaa"` translucent, `"none"` not at all (round 08 P3.1). The frame and the pads are never filled, so it shows through them. A PDF or SVG with `"none"` has no background; a PNG keeps the alpha. ROOT writes its PNGs RGB only, so for a background that is not opaque Paint draws the page on white and on black and writes an RGBA PNG itself (libpng, `// requires: pkg:libpng`): each pixel's alpha is what the two differ by, laid over the background. mpl passes `transparent` or `facecolor` to `savefig`.
- `page.aspect` (default `"auto"`): a number is the main frame's height over its width, with `page.size = [width, "auto"]`; the page is then as tall as that frame needs with the margins and, on a page with a ratio pad, the pad at `ratio.heights`, `ratio.gap` apart (Paint's `Style::fitHeight`, mpl's `_size`; the titles' extra room is not counted). Either without the other is refused, by Paint and by `plot.style_of`.
- `axes.ticks = { x = …, y = … }` (default `"auto"`, each tool's own): a whole N gives at most N labelled ticks at ROOT's step (the smallest 1, 2 or 5 × 10^k that does), 5 minor between, in both backends (round 08 P3.2). Paint sets `SetNdivisions(N + 500)`; mpl a `MultipleLocator` at `transforms._step`, as its ratio pad already matches ROOT's. A log axis keeps its decades; the ratio pad's y stays `ratio.divisions`'.
- `axes.grid` (default `"none"`; `major`, `both`): lines across every frame at the major ticks, `#b0b0b0`, and with `both` at the minor ones, `#dddddd`, 0.5 pt, under the curves (over a heat map's cells). Paint uses ROOT's grid for the majors and its own lines at ROOT's minor ticks (`minorTicks`). Under `"auto"` ticks the two backends' grids differ as their ticks do: ROOT's 510 divisions are denser than mpl's.

- `axes.scale = { x = …, y = …, z = … }` (default `"auto"`) chooses each axis's scale in both backends (round 08 P3.3): `"auto"` is the page's own (its `.plot`'s `LogX`, `LogY`, `LogZ`, which the page document still carries as `logx`, `logy`, `logz`), else `"linear"`, `"log"`, and for x and y `"symlog"` or `"logit"`. `symlog` is matplotlib's form: linear within ± `axes.symlog_linear` (default 1.0), base-10 logarithmic past it, one decade's length for the linear part. `logit` is log10(v / (1 − v)), for values inside (0, 1). One owner resolves it in each place that needs it: Paint's `Page.hh`, mpl's `_scale`, the runner's `plot.scale_of` (the fill check, the statistics' log x).
- Paint draws a symlog or logit axis by transforming what it draws (`Transform.hh`'s `Scale`, `scaled`): the curves and ranges in the axis's coordinates, the up and down errors each transformed (`Series::errUp`), and its own ticks and labels (`ticksOf`, `tickLabel`, `Draw.hh`'s `scaledAxis`): 0 and ±10^k on symlog with 2…9 × 10^k minors, 10^-k, 0.5 and 1 − 10^-k on logit. ROOT's labels on that axis are hidden, not removed, so the title keeps its place. The ratio pad divides the curves' own values, on the transformed x. A logit axis's open ends are Paint's (halfway from the nearest value to 0 or 1), handed to mpl: `x_tool`, `y_tool` are never true there.
- A value outside (0, 1) on logit is not drawn, nor an error end past it: mpl then drops that whole error bar where Paint draws the half inside; mpl labels fewer logit ticks and no symlog minors. Signatures of the tools.
- A heat map's x and y are linear or log; `symlog` and `logit` are refused, by Paint and by the runner. `fill = "zero"` needs a linear or symlog y.
- Palettes are data (round 08 P4.1, P4.2): `framework/plot/palettes.toml`'s `[palettes]`, `distinct` (the default: Okabe–Ito's strongest, then Tol's darker, 12), `rainbow` (12), `similar` (7, one hue light to dark, for an ordered scan), `mkhtml` and `paint` (both the five rivet-mkhtml colours, YODA 2.1.4's `axes.prop_cycle`). `curves.palette` takes a name or a list of colours. Paint (`Style.hh`'s `paletteNamed`), the runner (`plot.palettes`, `palette_of`, which a set's colour axis uses) and mpl (`_palette`) each read the file; the runner refuses an unknown name. More curves than a palette holds: it is served again from its start, and each backend says so once a page (Paint's warning, which the runner now passes on with any other Paint warning on a page it drew; mpl's `draw`). `heimdall:root` keeps the five (`palette = "paint"`). The file is not in `framework/presets/`, whose every `.toml` is a `heimdall:` preset. `tests/runner/test_palettes.py` holds each palette's scores as floors: WCAG contrast on white, CIE76 ΔE, and ΔE under deuteranopia (Machado 2009).
- `[plot].logx`, `logy`, `logz` (in `[plot]`, a set's or a figure's table) are gone from the schema: `style.axes.scale` sets them. A metric figure's page stays linear.

## No longer holds

- `logy`, `logx`, `logz` are `[plot]` page keys over the `.plot`'s flags (plots-figures, plots-curves, the settings reference).

- A heat map is Paint's alone; mpl leaves it, and the plot stage says so; Paint colours it `kBird` (plots-figures, plots).
- A colour's `aa` is drawn opaque; a band's and a fill's alpha is always the style's (P2.5, P2.6).
- A colour may be a ROOT name (`"kBlue+1"`) or number; `data.marker` is ROOT's marker number (plots-curves, plots-sets, plots-style).

## Decisions

## Stable pages need

- plots-curves (its `kBlue+1` example), plots-sets: colours are `#rrggbb` or `#rrggbbaa`; `data.marker` takes a name.
- plots-figures: a heat map is no longer "Paint alone"; `heat.map` chooses its colours; its `logy = true` example is `style.axes.scale.y = "log"`.
- plots-style, plots-curves: `curves.palette` takes a palette's name (`distinct` by default, `framework/plot/palettes.toml`) or a list of colours.
- plots-curves: `fill = "zero"` is refused on a log or logit y (`axes.scale.y`), not "a page with `logy`".
