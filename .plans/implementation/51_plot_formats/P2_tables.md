# P2 · CSV and TSV

## P2.1 The parser · S
- **Acceptance:** `formats.table_objects(path)`: `.csv` split on commas, `.tsv` on tabs (Python's `csv`); `#` lines are comments; a header row is required. Columns: `xlow`, `xhigh`, `y`; errors as `err`, or `err+`/`err-`, or sources `err_<source>` / `err_<source>+`/`err_<source>-`; an optional `path` column (several objects in one file; else one object, `/<file stem>`). Each object an `Estimate1D` with its sources (R2). Refused, naming the line: no header, an unknown column, a missing edge, a non-number, edges that overlap or are not increasing, `err+` without `err-`.
- **Files:** `formats.py`.
- **Check:** `tests/runner/test_formats.py`
- **Blocked by:** P1

## P2.2 Converted once · XS
- **Acceptance:** `formats.as_yoda(path, folder)`: a `yoda` kind as it is; a `foreign` one written to `<folder>/<name>.<sha16>.yoda`, stamped by size and mtime, rebuilt when the source changes (R3).
- **Check:** `tests/runner/test_formats.py`
- **Blocked by:** P2.1

## P2.3 As reference data · S
- **Acceptance:** `[plot.data] file = "theory/nnlo.csv"` (under `datasets/`) is drawn and measured: `data_source` returns the converted file (`<work>/.cache/datasets/`); a map's value is the object's path (`/nnlo` or the `path` column's). plotdoc records the source file, not the cache.
- **Files:** `plot_data.py` (`data_source`), `plotdoc.py` where it records the file.
- **Check:** `tests/runner/test_formats.py` and the plot data tests (`tests/runner/test_plot_data*.py`)
- **Blocked by:** P2.2

## P2.4 As a member and in overlay · S
- **Acceptance:** a plot document's member naming a `.csv` is drawn (`assembled` converts foreign files as it does ROOT); `heimdall u-res overlay a.yoda b.csv` draws both.
- **Files:** `plot_data.py` (`assembled`), `overlay.py`.
- **Check:** `tests/runner/test_formats.py tests/runner/test_overlay*.py`
- **Blocked by:** P2.2

## Log
- P2.1 done: `formats.table_objects`; `.csv`/`.tsv` foreign; a gap bin carries every named source at zero so `stat` stays whole (the engine needs it on every bin); test_formats 22 passed.
- P2.2 done: `formats.as_yoda` (sha16 of the source's full path; size+mtime stamp; written through a .partial) and `foreign_text` (tables by YODA, ROOT by hepfiles.root_text until P4); test_formats 25 passed.
- P2.3 done: `data_source(..., convert=True)` converts a foreign reference into cache_root()/datasets; plotdoc records the source (convert=False); a file plot does not read is refused. commands.md regenerated (P2.1's endings in overlay's help). test_formats, test_plot*, test_docs: 1055 passed; test_mpl_cycles_mkhtmls… fails at HEAD too (mkhtml palette is nine colours since f815a66): not this round's.
- P2.4 done: `assembled` converts any foreign member (formats.foreign_text); overlay converts a non-ROOT file and --data into its work folder's tables/. Fixed overlay.files' `formats` parameter hiding the formats module (P1's: every overlay raised); test_heimdall_plot's Rivet hint text updated to P1's wording. test_plot_inputs, test_formats, integration/test_heimdall_plot: 54 passed.
