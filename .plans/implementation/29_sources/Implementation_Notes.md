# Implementation Notes

Each decision made off the plan: its date, step, why and where.

## 2026-12-02 · P5c.1 · the reference file found by a search, not `rivet.findAnalysisRefFile`
`findAnalysisRefFile` needs the rivet Python module imported into Heimdall's process (and Rivet's C++ library loaded with it) for one path lookup. `plot_data.rivet_reference(analysis)` searches the same places in the same order: `RIVET_DATA_PATH` first, then Rivet's installed data folders (`hepfiles.rivet_dirs()`), for `<Analysis>.yoda` (or `.yoda.gz`). Not found: an error naming the analysis and every folder searched. Rivet's version comes from `rivet-config --version`, read once.

## 2026-12-02 · P5c.1 · the tests where the CLI's tests are
The plan's check names `tests/runner/test_plot.py -k overlay_ref`. `heimdall overlay`'s own tests are in `tests/integration/test_heimdall_plot.py`, so the new ones are there, and P5c.2's in `test_plot_stage.py` beside the other `[plot.data]` tests.

## 2026-12-02 · P5c.2 · the version key "version", not "rivet"
The page document's data records Rivet's version under `version`: the core runner may not name a tool in a string (`test_the_core_names_no_tool`), and `analysis` says what it belongs to.
