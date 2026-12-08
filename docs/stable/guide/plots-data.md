---
id: plots-data
summary: reference data on pages, why the map is explicit, and ratio pads
code: framework/runner/plot.py
---

# Reference data and ratios

```toml
[plot.ratio]
show = true                               # MC/Data in a ratio pad

[plot.data]
file   = "rivet:ZEUS_2012_I1116258"       # Rivet's own; a bare name is under datasets/
legend = "ZEUS 2012"

[plot.data.map]                           # explicit: never matched by name
"d01-x01-y01" = "/REF/ZEUS_2012_I1116258/d01-x01-y01"
"d09-x01-y01" = "/REF/ZEUS_2012_I1116258/d09-x01-y01"
```

- **Data are drawn only on pages the map names,** aligned to the MC's bins: cut to their longest run of bins whose edges line up, or dropped with a warning.
- **The map is explicit** because ZEUS's `d08` and `photo_eic`'s `d08` are different observables.
- **The ratio pad** is each curve over the data. Without data, or with `data.use = false`, each curve over the page's first curve.
- **A configuration's own data:** `[cfgs.<name>] data`, in place of `[plot.data]`.
- **`rivet:` in the map:** a value `"rivet:<Analysis>"` is that analysis's `/REF/<Analysis>/<object>` in its reference file, found as Rivet finds it (`RIVET_DATA_PATH`'s places, then `build/Rivet`, then Rivet's data directory), once a drawing. A map whose values are all `rivet:` needs no `file`. The page document records the file, the analysis and Rivet's version.
- **The data's errors:** `data.errors = "split"` draws a `stat` source's part as an inner bar inside the total; asymmetric errors are drawn as the input has them, and the statistics take their mean.
- **Normalised against the data:** `curves.normalise = "data"` puts each curve at the data's area over the data's bins (refused on a page without data); `"reference"` at the reference's; `[stats] normalise` takes `false`, `"area"` or `"data"`.
- **Fits** (`[[plot.fits]]`, [plots-curves](plots-curves.md)) write `plots/<set>/fits.csv`, a row a fitted parameter.
