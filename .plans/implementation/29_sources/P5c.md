# P5c · Sources: item 3

From [design plan 16's P5](../../design_plans/16_mpl_only/P5_expansion.md), moved here 2026-11-30 (this file owns these steps now). Shared rules: [mpl_common.md](../mpl_common.md). New keys go into `framework/plot/style/base.toml` (a look key) or `framework/schema/run.toml` (what is drawn), the explain pages, and `tests/runner/test_style_read.py`.


### P5c.1 Rivet's reference data in `overlay` (S)
- **Acceptance:**
  - `overlay --ref ANALYSIS[:GLOB]` finds the reference file by `rivet.findAnalysisRefFile`, and draws its objects matching the overlaid objects' paths as data (`/REF/…` matched to `/…`).
  - `--data FILE` takes any YODA as data. Not found: an error naming the analysis and the path searched.
- **Check:** `PYT tests/runner/test_plot.py -k overlay_ref` (with a fixture analysis's ref file on `RIVET_DATA_PATH`).
- **Files:** `framework/runner/overlay.py`, `cli_parse.py:213-219`.
- **Seam:** `heimdall overlay` on a fixture YODA with `--ref`.
- **Blocked by:** P3.5.
- **Log:**
  - 2026-12-02: `overlay --ref ANALYSIS[:GLOB]` and `--data FILE` (`cli_parse`, `cli_plot`, `overlay.reference`, `overlay.data_for`); the file found by `plot_data.rivet_reference` (Notes: a search of Rivet's data path, not `findAnalysisRefFile`). A page with data takes the ratio label "MC/Data"; the document's `data` records the file, the analysis and Rivet's version. Completion: `--data` a file, `--ref` free text.
  - Check: `tests/integration/test_heimdall_plot.py -k overlay` (Notes: the CLI's own tests live there): `test_overlay_ref_draws_rivets_reference_data_as_data` (both forms) and `test_overlay_data_takes_any_yoda_and_an_unknown_analysis_is_said` pass, and fail on the old code (stashed).

### P5c.2 `rivet:` in `[plot.data].map` (S)
- **Acceptance:**
  - A map value `rivet:ANALYSIS` resolves as P5c.1 does, recorded in the page document as the resolved path and the Rivet version.
- **Check:** `PYT tests/runner/test_plot.py -k data_map_rivet`.
- **Files:** `framework/runner/plot_data.py:110-130` (`data_source`), `plot_checks.py:45-50`.
- **Seam:** a page document's data entry.
- **Blocked by:** P5c.1.
- **Log:**
  - 2026-12-02: a `[plot.data].map` value `"rivet:<Analysis>"` is `/REF/<Analysis>/<object>` in the file `rivet_reference` finds (`plot_pages._reference`); a map of `rivet:` values alone needs no `file` (`plot_checks.validate`); the document's `data` records file, analysis and version; `report_place` prefers it.
  - Check: `tests/integration/test_plot_stage.py -k data_map_rivet` passes, and fails on the old code (stashed).
