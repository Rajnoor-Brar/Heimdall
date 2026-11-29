---
id: plots-curves
summary: curves' labels and looks, per quantity value, per tag across Runs, and bands
code: framework/runner/plot.py, framework/runner/plotdoc.py
---

# Curves: labels, looks and bands

A curve is labelled by its points' `label`s, joined with `, `, and drawn in the next colour of the style's palette (`curves.palette`: a name in `framework/plot/palettes.toml`, `distinct` by default, or a list of colours; served again from its start past its end, said once a page). A quantity can give a point its own look, kept on every page:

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

**Alphas**, one rule in both backends: a drawn thing's own key (a look's `alpha` or `fill_alpha`, a `curves.between` entry's `alpha`); else the style-wide key (`curves.alpha`, `data.alpha`, `curves.band_alpha`, `curves.fill_alpha`) where a layer above `base.toml` sets it; else its colour's `aa` / 255; else `base.toml`'s. So `"#3366FF80"` draws at 0.5 unless a config says otherwise. The reference's look is `data.colour` (`#000000`), `data.alpha` and `data.marker`, a name from `src/Apps/Paint/markers.toml` (`circle` by default; `square`, `triangle-up`, `triangle-down`, `diamond`, `cross`, `star`, `open-circle`, `open-square`, `open-triangle-up`).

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

The legend entry ends `(scale envelope)`. A band must be a curve axis: varied, not `plot_points`, not combined. Every backend draws it, at `curves.band_alpha`.
