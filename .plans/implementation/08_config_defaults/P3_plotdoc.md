# Phase 3 · Plot documents name and read their presets

### Step 3.1 · `[source] presets` (S)
- **Acceptance:** R8. A new document carries `[source] presets`; `plotdoc.load` lays the named presets under the document; a document written in the test's scratch without the key draws as before (`tests/reference/` is never touched); a record's snapshot holds the preset's copy (`_imported_files`), and `heimdall reproduce` reads it.
- **Files:** `framework/runner/plotdoc.py` (writer and `load`), `framework/runner/config.py` (the merge factored, if needed); `docs/live/presets.md`; `tests/runner/test_plot.py`, `test_snapshot.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_snapshot.py -k presets`
- **Blocked by:** 2.2.

## Log
