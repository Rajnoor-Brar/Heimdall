# P4 · The TeX walk, heimdall.sty, the project, latexmk (E-4)

Design: [R43](../../design_plans/20_stats/R43_documents.md) § TeX and latexmk (T1, D11, D18, D19).

**P4.1 The walk and the style** (M).
- `documents/tex.py` walks the tree into a project: `main.tex`, `heimdall.sty`, `sections/NN_<id>.tex` (each `\input` by `main.tex`), `tables/*.tex`, `figures/` (the views' PDFs, copied or linked), `latexmkrc`.
- **`heimdall.sty`** from the documents' looks and `[layout]`, a part per engine:
  - lualatex: `fontspec`, the TeX Gyre and Latin Modern OpenType fonts (all present, Found while planning), `unicode-math`; no `\DeclareUnicodeCharacter`.
  - pdflatex: today's `inputenc`, `fontenc`, `textcomp` and `typeset.unicode`'s declarations.
  - Both: geometry, xcolor, graphicx, array, longtable, booktabs, fvextra, enumitem, titlesec, titletoc, fancyhdr, lastpage, microtype, hyperref with bookmarks mirroring the tree.
- Today's table, ranking and text typesetting (`typeset.table`, `ranking`, `text`) move into `tex.py`'s block renderers, their output unchanged for the same item.
- Acceptance: the fixture project compiles under lualatex and pdflatex, by latexmk; its bookmarks follow the tree; a table item gives today's TeX for the same input.
- Check: `python -m pytest -q tests/runner/test_documents_tex.py` (new).
- Blocked by: P1.3.

**P4.2 The project and its notes** (S; D18, D19).
- `documents/project.py`: the manifest of the files Heimdall writes. Heimdall writes only those, removes a stale one it wrote, and never touches another file in the folder.
- **Notes:** `<work dir>/notes/<document>/<section>.tex`, copied in at each build; `main.tex` inputs `notes/<section>.tex` after its section when the file exists.
- **Where:** the summary's project in the set's cache folder (where `summary_model.py:644` lays it out today); the report's beside it (round 57).
- Acceptance: a note survives a rebuild and appears after its section; a file not in the manifest is kept; a section dropped from the tree takes its file with it.
- Check: `python -m pytest -q tests/runner/test_documents_tex.py`.
- Blocked by: P4.1.

**P4.3 latexmk, the one typesetter** (S).
- `documents/typeset.py` (or within `tex.py`: the implementer's, said): one `latexmk -lualatex` (or `-pdf` for pdflatex) job in the project's folder, `-interaction=nonstopmode -halt-on-error`, as a drawing job of the graph (R41), its failure the log's first error.
- It reads the `.aux` for each section's page (for P3.1's links).
- **`SOURCE_DATE_EPOCH`** is set to the tree's stamp time, so the same input gives the same PDF bytes (P6.3 relies on it).
- Check: `python -m pytest -q tests/runner/test_documents_tex.py`.
- Blocked by: P4.2.

**P4.4 pdflatex called nowhere** (S; D3).
- The report's `_typeset` (`report.py:160-177`) runs the engine's latexmk job with `pdflatex` (its preamble is pdflatex's until round 57); `report.py:223,234`'s `shutil.which("pdflatex")` asks for `latexmk` and the engine.
- `grep -rn '"pdflatex"' framework` finds only `heimdall.sty`'s engine choice and the latexmk job.
- Check: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_report_draw.py tests/runner/test_report_build.py`.
- Blocked by: P4.3.

**P4.5 Doctor and check** (S).
- `heimdall doctor`'s system rows: `latexmk`, `lualatex`, `pdflatex`, each with its version, and each package `heimdall.sty` loads by `kpsewhich`. `heimdall check` names a missing one where an errand draws a summary.
- **Without them:** the summary's web page alone, said once with the hint naming what is missing.
- `recipes/settings.toml`'s apt list gains `latexmk` and `texlive-luatex` (and `texlive-fonts-extra` if a font is not in the three listed; read at pickup with `dpkg -S`).
- Check: `python -m pytest -q tests/runner/test_doctor*.py tests/runner/test_config.py` (names read at pickup).
- Blocked by: P4.3.

**P4.6 Live doc** (XS). `docs/live/documents.md` § TeX. **V598:** latexmk is the one typesetter; lualatex by default, pdflatex an option; a document's TeX is a project of named files, and Heimdall writes only its manifest's.
- Blocked by: P4.4, P4.5.
