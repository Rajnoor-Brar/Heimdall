# P3 · The report's keys; the default report; milestone

**P3.1 `[report.layout]`** (S; U2).
- The report's look keys move under `[report.layout]`, the documents' `[layout]` keys (`schema/documents.toml`): `font`, `size`, `accent` (a token, R43), `contents` (contents depth), `columns`, `density`. A section's `columns` and `layout` stay a section's.
- The old keys are refused naming the new, by a table beside `schema/report.toml` (P0.2's rule): `[report] density is [report.layout] density (round 57): forge/rewrites/stats_forms.py rewrites it`.
- Check: `pytest -q tests/runner/test_report.py tests/runner/test_config.py tests/runner/test_key_spelling.py`.
- Blocked by: P2.1.

**P3.2 The script extended** (S).
- `forge/rewrites/stats_forms.py` (gitignored) gains the report's moves: each old key to `[report.layout]` in `configs/**/*.toml`, each Run's snapshot config (its digest recomputed) and any recipe file the report reads (read at pickup: `report_sources`' recipe paths).
- Its rules stand (work.md § Rewriting a work dir); its tests gain a fixture of each old key.
- Check: `pytest -q forge/rewrites/stats_forms/tests/`.
- Blocked by: P3.1.

**P3.3 Live doc** (XS). `docs/live/documents.md` § The report. **V600:** the report is a preset of the documents engine, results first; its sources, recipes and drawing stay the report command's.
- Blocked by: P3.1.

**P3.4 Milestone: the copy's report** (S). The default report over `forge/scratch/round57/study/` (round 43's study copied), beside the same over the old pipeline (the parent of P2's first commit, as round 43's `study_old/`): text and numbers compared, each difference listed with its cause.
- Blocked by: P3.2.
