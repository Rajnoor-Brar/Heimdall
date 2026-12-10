# Design plan 25: more input formats for plot

**Status:** approved 2026-12-08: every decision as recommended (D1–D6). Source: the developer's request of 2026-12-08: `.yoda.h5`, HEPData, CSV/TSV; ROOT (TProfile, TH2, a chain's ROOT product) through a converter tool.

## Context (read from the code, 2026-12-08)

- **Everything downstream reads YODA text.** `hepfiles.py` reads YODA with regular expressions, standard library only (`hepfiles.py:1-7`); `hepfiles.objects`, `objects_2d`, the /RAW twins and the counters all take `yoda_text(path)` (`hepfiles.py:34`), which opens `.gz` transparently (`hepfiles.py:29`).
- **What a point's pages read:** `plot_data.YODA_SUFFIXES = (".yoda", ".yoda.gz")` (`plot_data.py:252`); `chosen` keeps a chain's products by that ending (`plot_data.py:264`), so a `.root` product is never read; `plot_checks` checks `plot_from` the same way (`plot_checks.py:398-402`).
- **The one existing converter:** `assembled` (`plot_data.py:287`) converts a document member's `.root` with `hepfiles.root_text` (uproot, imported lazily: `hepfiles.py:65`), one curve only (`hepfiles.py:100`). `root_curves` keeps classes starting `TH1` or `TGraph` (`hepfiles.py:78`): **a TProfile and a TH2 are skipped silently.**
- **Overlay** takes `.yoda`, `.yoda.gz`, `.root` (`overlay.py:27`, `cli_plot.py:38`, `cli_plot.py:490`).
- **Reference data:** `[plot.data] file` is a path under `datasets/`, or a map value `rivet:<Analysis>` found by `plot_data.rivet_reference` (`plot_data.py:94`): `<analysis>.yoda` then `.yoda.gz` in each place ([plots-data](../../../docs/stable/guide/plots-data.md)).
- **The stack's YODA** is 2.1.4 and its Python here reads and writes `.yoda.h5` (`yoda.readH5`, `writeH5`; a write and read back checked 2026-12-08). H5 is optional in the build: `--disable-h5` by default, `--enable-h5` with the stack's HDF5 (`recipes/toolkits/standard.toml:198-201`). A stack without it cannot read `.yoda.h5`.
- **YODA ships `root2yoda`** (`<stack>/yoda/bin/root2yoda`): PyROOT, `yoda.root.to_yoda` over every object, TH1F copied to TH1D, `--divbinsize` deciding whether contents are divided by bin width. Heimdall has `yd2rt` (YODA → ROOT) and no tool the other way.

## The design

**One importer seam.** `hepfiles.importers`: a table from a file's ending to a function giving YODA text, the only place a format is known. `.yoda` and `.yoda.gz` are read as now; every other format is converted once into the Run's `inputs/` (stamped by size and time, as `assembled` already does) and from then on is YODA text like any other. `YODA_SUFFIXES`, `is_plot_file` and the CLI's checks read the table, so overlay, members, chain products and reference files accept the same set. A converter's import (`yoda`, `uproot`) stays lazy and inside its function, so the runner stays standard library.

## Phases

- **P1 the seam and `.yoda.h5`.** The table; `.yoda.h5` through `yoda.read` then `yoda.writeYODA` to text. Accepted as a chain product, a member, an overlay file, a `datasets/` reference, and `rivet:` (`<analysis>.yoda.h5` after `.yoda.gz`). A stack built without H5 is refused naming the build option.
- **P2 CSV and TSV.** A strict table (format under D4) becomes a Scatter2D; `.csv` comma, `.tsv` tab. As reference data, a member, and overlay.
- **P3 HEPData.** A map value `hepdata:ins<N>[v<V>]/<table>` resolves from a file kept in `datasets/hepdata/`, filled by an explicit fetch command (D2, D3), never during a drawing.
- **P4 ROOT (if D5 takes it).** A chain tool `rt2yd`, the mirror of `yd2rt`; the in-plot converter's class gap (TProfile, TH2) closed so members and overlay agree with it.
- **P5 docs.** plots-data, plots, overlay's page, tools overview and a tool page for `rt2yd`, the glossary; decisions noted.

## Decisions (the gate)

- **D1 One seam for every format.** Recommended: yes, as above. Else each reader grows its own ending list again.
- **D2 HEPData fetching.** Recommended: an explicit `heimdall utils hepdata ins<N>[v<V>]` that says the size, then fetches the record's YODA export into `datasets/hepdata/ins<N>v<V>.yoda`, the version pinned in the name; a drawing only reads from there and, if missing, is refused with that command as the hint. Why: a drawing stays offline and reproducible (a Slurm node can lack DNS: [cluster](../../../docs/stable/setup/cluster.md)). Else: fetch on first draw, cached.
- **D3 HEPData's format.** Recommended: the record's YODA export (no new parser; one file holding every table). Else: its YAML or CSV per table.
- **D4 The CSV format.** Recommended: a header row required; columns `xlow`, `xhigh`, `y`, then errors as `err` (symmetric) or `err+`/`err-`, or several sources as `err_<source>` / `err_<source>+`/`-` (feeding `data.errors = "split"`); an optional `path` column to hold several objects in one file, else one object per file, named by the map; `#` lines are comments. Bin edges required, as data are aligned to the MC's bins by edges. Else: also accept `x` with no edges (digitised points), drawn but never aligned or measured.
- **D5 ROOT.** Your reading is right, and recommended with one change: a chain tool `rt2yd` that writes `.yoda` (or `.yoda.h5`) from a point's ROOT product, so plot keeps reading YODA alone from a chain. Its converter is Heimdall's own (uproot, in `hepfiles`), not YODA's `root2yoda`, so a chain, a member and overlay convert alike with one rule and no PyROOT. Then the class gap is closed once, in that converter: TProfile as a Scatter2D of its means, TH2 as a 2D heat page. Else: wrap `root2yoda` (upstream-maintained, PyROOT needed; the member and overlay path would then convert differently).
- **D6 A ROOT histogram's contents.** Recommended: taken as they are, never divided by bin width (`root2yoda`'s default); a tool option `divide_width = true` to divide. Applies to D5.

## Assumptions (correct any)

- Reading only: no tool is changed to write `.yoda.h5`, so no identity moves. `rt2yd` is new and touches no existing point.
- 1D tables only for CSV and HEPData in this plan; a 2D HEPData table is skipped and said.
- A converted file is a Scatter2D: statistics that need fills or raw counts treat it as they treat reference data now.
- `datasets/hepdata/` is in the work dir (it is the user's, kept and committed with the study), not Himinbjorg.

## Not yet specified

- HEPData's YODA export: how it names objects for a record with no Rivet analysis (`/REF/<?>/d01-x01-y01`), and the size of a large record. Researched at P3 against one public record, with your yes for the download.

## Always / Never

- Always: one importer table; conversions cached in `inputs/` and stamped; a format's import lazy.
- Never: a network fetch inside a drawing; a format guessed from content rather than its ending.

## Decision log

- 2026-12-08, the gate: D5 `rt2yd` with Heimdall's own uproot converter, which members and overlay share (so D1's one seam); D2 an explicit fetch command, a drawing never on the network; D3 HEPData's YODA export (the fetch saves it); D4 bin edges required; D6 a ROOT histogram's contents as they are, `divide_width` to divide. The assumptions stand.

## Progress
