---
id: live-formats
summary: the files plot reads, by ending: YODA's as they are; tables, HEPData submissions, ROOT files converted first; heimdall utils hepdata; rt2yd
affects: plots, plots-data, runner, tools-overview, commands
issue: none
code: framework/runner/formats.py, framework/runner/hepfiles.py, framework/runner/plot_data.py, framework/tools/rt2yd/tool.toml, framework/bin/rt2yd
---

# The files plot reads (live)

## Now holds

- **One table, by ending** (`formats.ENDINGS`): every reader asks it, so a chain's products, a plot document's member, `heimdall u-res overlay` and reference data accept the same files. The ending alone decides, never the content; a folder holding `submission.yaml` is a HEPData submission too.
- **Read as they are:** `.yoda`, `.yoda.gz`, `.yoda.h5`. A chain's products of these endings are what a point's pages read, and Rivet's own reference data (`rivet:<Analysis>`) is looked for as each in turn.
- **`.yoda.h5`** is read by YODA's Python; the runner's questions of text (which objects get pages, `/RAW` twins, counters, filled histograms) are asked of the text YODA writes from it, kept in memory, never written. A YODA that cannot read it (one built without HDF5) is refused with YODA's own words and how to tell: `HAVE_HDF5` in `$(yoda-config --includedir)/YODA/Config/BuildConfig.h`; the stack's `hdf5` option builds it with it.
- **Converted first** (`formats.as_yoda`), once: written to `<name>.<sha16 of its full path>.yoda`, stamped by the source's size and mtime (every file's, for a folder), converted again when one changes. Where: reference data in `<work>/.cache/datasets/`; a member in its Run's `inputs/` (with the point's other sources); an overlay's file and `--data` in the overlay's own work folder.
- **Where each is accepted:** `[plot.data].file` (a plot document records the file itself, the stats stage and pages read its conversion); a plot document's member; `heimdall u-res overlay FILE… [--data FILE]`.

### Tables: `.csv`, `.tsv`

```
# a comment
path,xlow,xhigh,y,err_stat,err_sys+,err_sys-
/MY/nnlo,0,1,2.0,0.1,0.4,0.3
```

- Split on commas (`.csv`) or tabs (`.tsv`). A header row is required: `xlow`, `xhigh`, `y`, and errors as `err` (unnamed), `err+`/`err-`, `err_<source>`, or `err_<source>+`/`err_<source>-`. `stat` is the engine's statistical part, drawn split from the rest.
- An optional `path` column makes several objects of one file (a missing `/` is added); without one, the file is one object, `/<file stem>`.
- Each object is an Estimate1D. Its rows increase without overlap; a gap between two rows is a bin without a value, every named source zero there.
- Refused, naming the line: no header, an unknown column, a missing value, a non-number, edges that overlap or do not increase, one side of an error without the other.

### HEPData submissions

- **Read in place, never unpacked:** a folder holding `submission.yaml`, a `.zip`, `.tar.gz` or `.tgz` archive of one (its `submission.yaml` found at any depth, the shallowest), or a single-file `.yaml`.
- **Names (R4):** each 1D table's each dependent column is `/REF/<record>/d<NN>-x01-y<MM>`, `<record>` the file's name without its endings (`ins1116258v1`), the table counted from 1 in `submission.yaml`'s order; a `Custom Rivet identifier` qualifier names it instead.
- **Errors** are sources by label (an unlabelled one is the unnamed source); `'5%'` is a percentage of the value, `''` a missing side (0); a label met twice adds in quadrature. A non-number value (`'-'`) is a bin without a value.
- **Skipped and said once:** a table of several independent variables, a table of points (no `low`/`high`), a bin with an infinite edge, a column whose bins overlap. **Refused**, naming the table: a data file that is missing, a column of another length than its variable.
- **`hepdata:<record>/<object>`** as a `[plot.data].map` value needs no `file` (as `rivet:`): it finds `datasets/hepdata/<record>.zip` (or `.tar.gz`, `.tgz`, or the folder `<record>/`); a record named without its version (`ins1116258`) is its latest saved, its objects named by that version. Missing, refused with `heimdall utils hepdata <record>` as the hint. The page document records the record and the archive's sha256.
- **Compared with HEPData's own YODA export** (ins1116258, 2026-12-08): every table's edges, values, errors and source labels agree; only the analysis part differs, the export naming the Rivet analysis (`/REF/ZEUS_2012_I1116258/…`).

### `heimdall utils hepdata RECORD [--list]`

- `ins<N>` or `ins<N>v<V>`: asks HEPData for the record's YAML archive (`https://www.hepdata.net/record/ins<N>?format=yaml[&version=V]`), says its size, and keeps it as `datasets/hepdata/ins<N>v<V>.<the ending HEPData serves>` (a `.tar.gz` today), the version read from its answer.
- **R5:** writes its `datasets.toml` entry (the url pinned to that version, its sha256), appended to the file's own text, so `heimdall utils setup` fetches it again elsewhere. Listed already with the same sha256: nothing; with another: refused.
- `--list` names a saved record's objects and their bins, and what is skipped, with no network. Run in a work dir only.
- **Open:** HEPData answers Python's urllib with 403 where curl is served (round 51 I2), so the fetch does not work in use yet.

### ROOT files

- **Each class its YODA object** (`formats.root_objects`, uproot): a TH1 or TProfile an Estimate1D of its contents (or means) and errors as `stat`; a TH2 an Estimate2D (heat pages); a TGraph (any errors) a Scatter2D; each at `/<its key>`. Rivet's `/RAW` and `/TMP` twins, its counters and `__entries` twins are left out; another class is said once, not converted.
- A member reads them so; App_yd2rt's file (a `paths` tree, a merged sweep) keeps its own reading: one curve per point in an overlay, refused as a member when it holds several points.
- **The `rt2yd` tool** (`framework/tools/rt2yd/`, `framework/bin/rt2yd`): `{exe} {input} {partial:output} [--divide-width] [GLOB…]`; options `select` (globs on the YODA path or its last part) and `divide_width` (a histogram's contents divided by its bins' widths, areas for a TH2); product `yoda`. A chain `… → rt2yd` makes a point plot reads. Its identity hashes the script and `framework/runner/formats.py` (R6, through `render.py`), so a converter change reruns its points and nothing else's.

## Decisions

- **D1 One seam** (round 51, design 25): a format is known in one place, and everything after it reads YODA.
- **R1 `.yoda.h5` needs no copy:** YODA reads it as it is; only formats YODA cannot read are converted to a file.
- **R2 Converted files are built with YODA's Python** (`Estimate1D` with error sources, written by `yoda.writeYODA`), so the split `stat` part and asymmetric errors come out as the engine reads them.
- **R3 Where a conversion lives:** as above, each stamped by its source's size and mtime.
- **R4 A HEPData record's name** is its objects' analysis part.
- **R5 The fetch writes a `datasets.toml` entry.**
- **R6 `rt2yd`'s identity** hashes the script and the converter.
- **A gap's bin carries every source at zero** (round 51 P2.1): the engine draws `stat` split only where every bin has it.
