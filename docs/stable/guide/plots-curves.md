---
id: plots-curves
summary: curves' labels and looks, per quantity value, per tag across Runs, and bands
code: framework/runner/plot.py, framework/runner/plotdoc.py
---

# Curves: labels, looks and bands

A curve is labelled by its points' `label`s, joined with `, `, and drawn in the next colour of the style's palette. A quantity can give a point its own look, kept on every page:

```toml
[quantities.pdf]
points = [
  { tag = "MSTW08lo",  value = "LHAPDF6:MSTW2008lo68cl",         label = "MSTW 2008 LO", style = { colour = "#EE3311" } },
  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO", style = { colour = "kBlue+1", line = "dashed", width = 1.5 } },
]
```

A row's `style` belongs to the Run, so a Run made before it does not have it. **`[plot.looks]`** gives looks in `[plot]` instead, so `--with <its errand file> --keep style` carries them to every Run, and a value commented out keeps its look:

```toml
[plot.looks.pdf]
NNPDF23lo = "#0067A5"
HERAPDF20JetsNLOEig = { colour = "#008856", line = "dashed" }
```

A look's keys are `colour`, `line`, `width`, `fill` (`none`, `zero` down to y = 0, `axis` down to the frame's bottom), `fill_alpha` (0 to 1) and `fill_colour` (the curve's colour when left out), wherever a look is written: a quantity's `style`, `[plot.looks]`, a set's `look` and a curves filter's styled values, which go over it ([plots-sets](plots-sets.md)). `fill = "zero"` on a log or logit y (`axes.y.scale`) is refused: `axis` is what is meant. A fill changes no statistic.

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
