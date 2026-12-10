# P1 · The seam and `.yoda.h5`

## P1.1 `formats`, the table of endings · S
- **Acceptance:** `runner/formats.py` (rank 0) holds `ENDINGS`: each ending (`.yoda`, `.yoda.gz`, `.yoda.h5`, then later phases') with its kind (`yoda`: read by YODA as it is; `foreign`: converted). `kind(path)`, `readable(path)`, `yoda_kind(path)`. Registered in `RANKS` and doc:runner's table.
- **Files:** `framework/runner/formats.py`, `framework/runner/__init__.py`, `docs/stable/internals/runner.md` (the rank row: a generated-or-authored check by test_docs).
- **Check:** `tests/runner/test_formats.py tests/runner/test_imports.py tests/runner/test_docs.py`
- **Seam:** the functions. **Blocked by:** —

## P1.2 Every ending check reads the table · S
- **Acceptance:** the nine places of the plan's "Found while planning" ask `formats`; behaviour unchanged for `.yoda`, `.yoda.gz`, `.root`.
- **Files:** `plot_data.py`, `overlay.py`, `cli_plot.py`, `cli_house.py`, `complete.py`, `cli_parse.py`, `plot_checks.py`.
- **Check:** `tests/runner/test_formats.py tests/runner/test_overlay*.py tests/runner/test_plot_inputs*.py tests/runner/test_complete*.py`
- **Seam:** the CLI's refusals and `chosen`. **Blocked by:** P1.1

## P1.3 `.yoda.h5` read · S
- **Acceptance:** `hepfiles.yoda_text` gives a `.yoda.h5` file's text through YODA (lazy import, cached by path and mtime), so `objects`, `/RAW` twins and counters work on it; a chain's `.yoda.h5` product is drawn; a member and an overlay file of `.yoda.h5` are drawn; `rivet_reference` tries `<analysis>.yoda.h5` after `.yoda.gz`. Several products of mixed kinds are assembled as now.
- **Files:** `hepfiles.py`, `plot_data.py`.
- **Check:** `tests/runner/test_formats.py` (an h5 file written by YODA in the test's scratch: its objects; `assembled` of a `.yoda` and a `.yoda.h5`)
- **Seam:** `hepfiles.objects`, `plot_data.assembled`. **Blocked by:** P1.2

## P1.4 A YODA without HDF5 · XS
- **Acceptance:** reading `.yoda.h5` with a YODA built `--disable-h5` is refused: `this YODA reads no .yoda.h5`, hint naming the stack's `hdf5` option (`recipes/toolkits/standard.toml`, `bifrost`).
- **Files:** `formats.py` or `hepfiles.py`.
- **Check:** `tests/runner/test_formats.py` (YODA's H5 reader faked absent, with the real function's type)
- **Blocked by:** P1.3

## Log
