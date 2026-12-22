---
id: plots-data
summary: reference data on pages, why the map is explicit, ratio pads, and the files plot reads: YODA, tables, HEPData, ROOT
code: framework/plots/plot.py, framework/core/primitives/formats.py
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

## The files plot reads

One table, by ending (`formats.ENDINGS`), answers every reader: a chain's products, a plot document's member, `heimdall u-res overlay` and reference data (`[plot.data].file`, `--data`) take the same files. The ending alone decides, never the content; a folder holding `submission.yaml` is a HEPData submission.

- **Read as they are:** `.yoda`, `.yoda.gz`, `.yoda.h5`; `rivet:<Analysis>` is looked for as each in turn. `.yoda.h5` is read by YODA's Python, the runner's questions of text asked of the text it writes, in memory. A YODA built without HDF5 is refused in YODA's words, naming `HAVE_HDF5` in `$(yoda-config --includedir)/YODA/Config/BuildConfig.h` (the stack's `hdf5` option).
- **Converted once** (`formats.as_yoda`) to `<name>.<sha16 of its full path>.yoda`, by YODA's Python, stamped by the source's size and mtime (every file's, for a folder) and converted again when one changes: reference data in `.cache/datasets/`, a member in its Run's `inputs/`, an overlay's file in its work folder.
- **Tables, `.csv` and `.tsv`:** a header row of `xlow`, `xhigh`, `y` and errors (`err`, `err+`/`err-`, `err_<source>`, `err_<source>+`/`-`; `stat` the engine's statistical part, drawn split); a `path` column makes several objects (`/` added), else one, `/<stem>`. Each is an Estimate1D: rows increase without overlap, a gap a bin without a value, every source zero there. Refused, naming the line: no header, an unknown column, a missing value, a non-number, edges that overlap or fall, one side of an error alone.
- **HEPData submissions**, read in place, never unpacked: a folder, a `.zip`, `.tar.gz` or `.tgz` (its shallowest `submission.yaml`), or one `.yaml`. Each 1D table's dependent column is `/REF/<name>/d<NN>-x01-y<MM>`, the table counted from 1 in `submission.yaml`'s order, a `Custom Rivet identifier` naming it instead. `<name>` is the Rivet analysis the record is, when the stack's Rivet has one (its `.info`'s `InspireID`: `/REF/ZEUS_2012_I1116258/…`, as HEPData's own YODA export, which agrees in every edge, value and error), else the record's file name less its endings (`ins1116258v1`), said when Rivet has two. Errors are sources by label, `'5%'` of the value, `''` a missing side, a label twice in quadrature; `'-'` a bin without a value. Skipped, said once: a table of several variables or of points, a bin with an infinite edge, a column whose bins overlap; refused, naming the table: a missing data file, a column of another length.
- **`hepdata:<record>/<object>`** as a map value needs no `file`: it finds `datasets/hepdata/<record>.zip` (`.tar.gz`, `.tgz`, or the folder); a record without its version is its latest saved. Missing, the hint is `heimdall utils hepdata <record>`. The page document records the record and the archive's sha256.
- **`heimdall utils hepdata ins<N>[v<V>]`** fetches the record's YAML archive (`https://www.hepdata.net/record/ins<N>?format=yaml[&version=V]`), asking as `User-Agent: Heimdall/<revision>` (HEPData answers urllib's own with 403), says its size, keeps it as `datasets/hepdata/ins<N>v<V>.<ending>`, and appends its `datasets.toml` entry (the url pinned to that version, its sha256), so `heimdall utils setup` fetches it elsewhere; one listed with another sha256 is refused. `--list` names a saved record's objects, bins and skips, offline.
- **ROOT files** (`formats.root_objects`, uproot): a TH1 or TProfile an Estimate1D (`stat` errors), a TH2 an Estimate2D, a TGraph a Scatter2D, each at `/<key>`; Rivet's `/RAW` and `/TMP` twins, counters and `__entries` left out, another class said once. App_yd2rt's file (a merged sweep) is one curve a point in an overlay, refused as a member holding several points. [`rt2yd`](../tools/rt2yd.md) converts in a chain.
