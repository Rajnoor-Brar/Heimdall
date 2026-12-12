# P2 · The report rendered by the engine (E-6, second half)

**P2.1 One walk for the report** (M; D2).
- The report's PDF and page come from `documents/tex.py` and `documents/html.py`, its TeX project beside the report (D19; where `report.tex` is today), typeset by latexmk with the layout's engine (lualatex, the pdflatex fallback as the summary's).
- Its figures stay its own jobs in the command's graph (V211, D2); `drawn.key` and the incremental rebuild behave as today: an unchanged report draws and typesets nothing.
- The report's page is the shell's `document` kind (breadcrumbs, the set's links, footer).
- Acceptance: the report's tests pass on the engine; a second `report` with nothing changed does nothing; one source changed redraws its figures and typesets once.
- Check: `pytest -q tests/runner/test_report.py tests/runner/test_report_build.py`; `taskset -c 0-5 nice -n 10 pytest -q tests/integration/test_report_draw.py`.
- Blocked by: P1.2.

**P2.2 The old renderers go** (S).
- `runner/report_place.py`, `report_tex.py`, `report_html.py`, `viewer.py`; `plot/figures/typeset.py`, `webpage.py`, `document.py`; `summary_model.py`'s report half and `summary_tables.py` where only they used it (grep at pickup). Each name another module still needs moves to `documents/` first.
- `runner/__init__.py`'s `RANKS` and the stable `runner.md` rank table: rows of removed modules go. The stable page is edited only as `test_docs` requires and said in Progress (its rank table is held to `RANKS`).
- `statstable.DRAWING_CODE` loses the removed files; every file still in exactly one code set.
- Check: `pytest -q tests/runner/test_imports.py tests/runner/test_sizes.py tests/runner/test_draw_stamps.py tests/runner/test_docs.py`; `ruff check framework`.
- Blocked by: P2.1.
