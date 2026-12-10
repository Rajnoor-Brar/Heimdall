# P5 · `cell` → `batch`

Design: [R42](../../design_plans/20_stats/R42_stats.md) Q1, S-25. One commit, no path changes.

**P5.1 The rename** (M).
- **What it is:** "cell" names a group of points run together (a sweep's batch). `grep -rnw "cells\?" framework` finds about 490 lines in about 40 files today. Some mean a grid cell (`plot/figures/layout.py`, `forms/contour.py`, a table cell): those stay.
- **How:**
  - a list of each file's hits, each read and marked batch or grid, kept in Implementation_Notes;
  - the batch ones renamed: identifiers, messages, docstrings, schema docs, live docs;
  - no file or folder is renamed: no path on disk changes (a Run's folders, `records/`, the store's keys);
  - a key a user writes that holds `cell` (today `report.toml`'s `[section.cells]`; `grep -nw cells\? framework/schema/*.toml` at pickup) becomes `batch`, the old key refused naming it, and P6's script rewrites it.
- **Paths keep their names:** `plots/totality/<cell>/…` in `figure_classes.toml` and a sheet's page globs name a folder on disk. The placeholder reads `<batch>`; the folders are as they were.
- **What may not move:**
  - an identity's or seed's parts: `identity.identity_parts`, `identity.seed_basis`, a tool folder's parts (invariants: ask first). If a hashed string holds "cell", it stays, and the line says why.
  - a stamp's inputs that would redraw every page: a stamp whose code file is touched moves anyway, and that is the round's one restat (S-28).
- Acceptance: the fast suite passes; `grep -rnw "cells\?" framework docs/live` finds only grid cells, each listed; no identity moves (`test_identity_golden.py` passes unchanged).
- Check: the fast suite (P7.2's command); `python -m pytest -q tests/runner/test_identity*.py tests/runner/test_docs.py tests/runner/test_key_spelling.py`.
- Files: the grep's list; `framework/schema/*.toml` + generated; `docs/live/`.
- Blocked by: P3.3 (rank's flags settled first), P4.5.
