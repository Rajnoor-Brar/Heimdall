# P5 · The summary on the engine (E-5)

Design: [R43](../../design_plans/20_stats/R43_documents.md) § The summary's organisation (D6); § Building a document; § Prose.

**P5.1 The blocks' fill** (M).
- `documents/blocks/<kind>.py`, each a `fill(block, inputs) -> (data, figure jobs)`, for: `title`, `contents`, `prose`, `tiles` (today's `facts_of`), `view` (a view's pages from `views/<view>/`, by its CSV's page list; D2), `table` (an analysis' table by id, from `numbers/`), `record` (the method record, today's), `files` (the user's PDFs or PNGs), `raw`.
- The block reads only the set's folder (`stats.folders`); it draws nothing (views are drawn by the stats stage).
- The runner's caller (Not yet specified, P5.1): read at pickup; if a new runner module is needed, its rank-table row is asked.
- Check: `python -m pytest -q tests/runner/test_documents_blocks.py` (new).
- Blocked by: P2.2, P3.1, P4.1.

**P5.2 The summary preset, results first** (M; D6).
- `documents/presets/summary.toml` and its sections, R43's order: title and contents; Overview (tiles, `leaderboard` and its table, `ranks`, the reading key); Marginals (`marginals` and its tables, `parallel`, `profile`, `duet_overview`, `duet`, `duet_matrix`, `sensitivity`, best by value); Where it goes wrong (`strata`: 10 in the PDF, all on the page; `consensus`); Trade-offs (`pareto`, `correlations`); Categories (a section per category); Method (the record, the notes). Appendices: each metric in detail (with `detail` on), every observable's strata (web page), the files.
- Today's `QUESTIONS` views not in that list (`forest`, `rank_spread`, `distribution`, `duet_slices`, `metric`, `observable_bars`, the pages table) keep their place in the part `QUESTIONS` gives them, so nothing shown today goes missing.
- A view a set does not draw (its `on` rule, or `-view`) is left out with no line; one that failed is `(not drawn)` (round 50's Z3).
- Templates: each section's `ask` and `reading`; `finding` for Overview, Marginals and Where it goes wrong, computed from the analyses' tables (D5, D14), each number linking to its method line.
- Check: `python -m pytest -q tests/runner/test_documents_summary.py` (new), `tests/runner/test_summary_layout.py`.
- Blocked by: P5.1.

**P5.3 Stamps and the stage** (S).
- Each block's stamp: its preset, its inputs' stamps, its look's resolved values, the engine's code (`documents/**/*.py`, templates, the web files): a new `DOCUMENT_CODE` beside `statstable.NUMBERS_CODE` and `DRAWING_CODE`, every file of `documents/` in exactly one (as round 44's P0.1).
- The stats stage's summary job: render the tree (HTML and TeX) in the parent, then latexmk, then poppler's pages (V373). A rebuild with no stamp moved does nothing; one block moved renders again and typesets once.
- Check: `python -m pytest -q tests/runner/test_stats_graph.py tests/runner/test_views_stage.py tests/runner/test_draw_stamps.py`.
- Blocked by: P5.2, P4.3.

**P5.4 Milestone: the copy's summary** (S).
- The copy's sets (`forge/scratch/round43/study/`, made as round 44's milestone was) measured and summarised on the engine: PDF, web page, page PNGs.
- Its text (`pdftotext`) and its numbers compared with the old pipeline's summary of the same sets: each difference listed with its cause (order, new parts, wording). The PDF's and the page's numbers equal (R43's E-5 check).
- Written in Progress with the paths.
- Blocked by: P5.3.

**P5.5 The old pipeline goes** (S; D3).
- `plot/figures/typeset.py`, `webpage.py` and `document.py` go, except what `report_tex.py`, `report_html.py` and `report_place.py` import (read at pickup by grep); each kept name is moved to `documents/` and re-exported, listed for round 57.
- `summary_model.py` keeps the functions the report calls (`report_sources.HEADLINE`'s), the rest gone; `summary_tables.py` likewise.
- `test_sizes` and `test_imports` pass; `ruff check framework`.
- Check: `python -m pytest -q tests/runner/test_sizes.py tests/runner/test_imports.py tests/runner/test_report.py tests/runner/test_report_build.py`.
- Blocked by: P5.4.

**P5.6 Live doc** (XS). `docs/live/documents.md` § The summary. **V599:** the summary is a preset of the documents engine, results first, the method last; its findings computed from the analyses' tables.
- Blocked by: P5.5.
