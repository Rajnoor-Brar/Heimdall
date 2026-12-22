---
id: plots-curves
summary: curves' labels and looks, per quantity value, per tag across Runs, bands, fills and stacks, pads and fits, labels on the frame
code: framework/painter/engine/fit.py, framework/painter/engine/ratio.py, framework/plots/plot.py, framework/plots/plotdoc.py
---

# Curves: labels, looks and bands

A curve is labelled by its points' `label`s, joined with `, `, and drawn in the next colour of the style's palette (`curves.palette`: a name in `framework/schemas/style/palettes.toml`, `distinct` by default, or a list of colours; served again from its start past its end, said once a page). A quantity can give a point its own look, kept on every page:

**On this page:** [Fills, stacks and colour by value](#fills-stacks-and-colour-by-value) · [Pads and fits](#pads-and-fits) · [Labels on the frame](#labels-on-the-frame)

```toml
[quantities.pdf]
points = [
  { tag = "MSTW08lo",  value = "LHAPDF6:MSTW2008lo68cl",         label = "MSTW 2008 LO", style = { colour = "#EE3311" } },
  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO", style = { colour = "#1f4ea8", line = "dashed", width = 1.5 } },
]
```

A row's `style` belongs to the Run, so a Run made before it does not have it. **`[plot.looks]`** gives looks in `[plot]` instead, so `--with <its errand file> --keep style` carries them to every Run, and a value commented out keeps its look:

```toml
[plot.looks.pdf]
NNPDF23lo = "#0067A5"
HERAPDF20JetsNLOEig = { colour = "#008856", line = "dashed" }
```

A colour is `#rrggbb`, or `#rrggbbaa` with an alpha; anything else is refused by the key that holds it. A look's keys are `colour`, `line`, `width`, `alpha` (its line, bars and markers), `fill` (`none`, `zero` down to y = 0, `axis` down to the frame's bottom), `fill_alpha` (0 to 1) and `fill_colour` (the curve's colour when left out), wherever a look is written: a quantity's `style`, `[plot.looks]`, a set's `look` and a curves filter's styled values, which go over it ([plots-sets](plots-sets.md)). `fill = "zero"` on a log or logit y (`axes.y.scale`) is refused: `axis` is what is meant. A fill changes no statistic.

**Alphas**, one rule: a drawn thing's own key (a look's `alpha` or `fill_alpha`, a `curves.between` entry's `alpha`); else the style-wide key (`curves.alpha`, `data.alpha`, `curves.band_alpha`, `curves.fill_alpha`) where a layer above `base.toml` sets it; else its colour's `aa` / 255; else `base.toml`'s. So `"#3366FF80"` draws at 0.5 unless a config says otherwise. The reference's look is `data.colour` (`#000000`), `data.alpha` and `data.marker`, a name from `framework/schemas/style/markers.toml` (`circle` by default; `square`, `triangle-up`, `triangle-down`, `diamond`, `cross`, `star`, `open-circle`, `open-square`, `open-triangle-up`).

**Between two curves**, `curves.between`, a page key (`[plot]`, a set's, a figure's: the most specific list wins whole):

```toml
[plot.curves]
between = [{ from = { pdf = "MSTW08lo" }, to = { pdf = "NNPDF23lo" }, colour = "#888888", alpha = 0.3, label = "PDF spread" }]
```

`from` and `to` are curve filters, as a set's `reference` is; on each page each must match exactly one curve, and their binnings must be equal, or the page is refused. `colour` defaults to `from`'s curve's, `alpha` to `curves.fill_alpha`; a `label` adds a legend entry. It is shaded in the main frame and, both curves divided by the reference, in the ratio pad.

**A band** folds a curve axis into an envelope:

```toml
[plot.curves]
band = ["scale"]   # per value of the other curve axes, one curve (the scale's first value), min–max shaded around it
```

The legend entry ends `(scale envelope)`. A band must be a curve axis: varied, not `plot_points`, not combined. It is drawn at `curves.band_alpha`.

## Fills, stacks and colour by value

- **How a fill is drawn:** a look's `fill_style` (or `curves.fill_style`), a `curves.between` entry's `fill_style`, and every band's `curves.band_style` take one grammar: `solid`, `outline` (its edge alone), `hatch:<pattern>` (matplotlib's marks, `/ \ | - + x o O . *`) or `solid+hatch:<pattern>`. A hatch takes `hatch_colour`, `hatch_alpha` and `hatch_width` (else `curves.hatch_width`). The legend's box is drawn as the fill is.
- **A stack:** `curves.stack = true` draws each curve as the sum of those before it and itself, in order, errors in quadrature; the top curve is the total, measured and drawn in the ratio pad. Curves of other binnings, or a band, are refused.
- **Colour by value:** a page of one quantity's values, more than `curves.colour_by_after` of them, is coloured by the value ([plots-style](plots-style.md#colour-by-value)); its curves leave the legend for a colour bar.

## Pads and fits

```toml
[[plot.pads]]                         # a figure's own list replaces [plot]'s
reference = "data"                    # or a curve's label, or "fit:<label>"
kind      = "pull"                    # ratio (the default), difference, pull
range     = [-3, 3]

[[plot.fits]]
curve = "NNPDF 2.3 LO"                # the first curve when left out
model = "gauss"                       # pol0–pol5, exp, gauss, power, or an expression in x
range = [5, 40]
draw  = "band"                        # line, or band: ±1σ
show  = "box"                         # legend, box, none
```

Each pad is drawn under the main frame against its `reference`, its `curves` (every curve but the reference when left out), with its own `height` and `label`. A pull is (curve − reference) / √(σc² + σr²). A fit is χ² over the bins in its range, by least squares for a polynomial and iminuit's MIGRAD otherwise; an invalid fit is not drawn, and the page says why. A set's fits are in `plots/<set>/fits.csv`.

## Labels on the frame

- **An analysis label:** `[plot.label] show = true` writes `text` in a corner of the main frame (`place`), citing `{analysis}`, `{summary}`, `{experiment}`, `{year}`, `{energy}`, `{inspire}` (from Rivet's AnalysisLoader) and `{run}`.
- **Named bins:** a named-bin object (`BinnedHisto<s>`) is categorical, a tick a name; `[plot.axes.x] categories = [...]` names a numeric object's bins. The data are aligned to the first curve by name.
- **Normalisation:** `curves.normalise` is `false`, `"area"`, `"data"` (each curve at the data's area over its bins), `"reference"` (at the reference's) or `"first"` (each divided by its first drawn bin).
