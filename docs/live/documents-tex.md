---
id: live-documents-tex
summary: the documents engine's TeX (round 43): a document's TeX is a project of named files, typeset by latexmk alone; Heimdall's own TeX Live
affects: plots-summary, outputs, fresh-machine, reports, settings-plot
issue: none
code: framework/documents/tex.py, framework/documents/latex/heimdall.sty.j2, framework/documents/project.py, framework/documents/typeset.py, framework/runner/doctor.py, recipes/texlive.toml, recipes/texlive.py, env/heimdall_env.sh
---

# Documents: the TeX (live)

The engine itself, its tree and its web page: [documents](documents.md).

## Now holds

- **The TeX** (`documents/tex.py`): a document is a project of named files latexmk compiles in its folder: `main.tex` (the front, each part's title, each section `\input` in the tree's order), `heimdall.sty` (the look and the layout, from `latex/heimdall.sty.j2`), `sections/NN_<id>.tex`, `tables/<block>.tex`, `back.tex` (the notes and terms), `latexmkrc`, and `figures/`, a relative link to the views' folder. `\hdPart` and `\hdSection` set the tree's numbers, not LaTeX's; each is labelled by its anchor and is a line of the contents, which are the PDF's bookmarks. A part's title heads its first section's page. The item renderers (table, ranking, text, images), the escaper and the densities moved from `plot/figures/typeset.py` and `layout.py`, which read them from here; their TeX is unchanged (`tests/golden/documents/`). Two columns (`[layout] columns = 2`) set the prose in `multicols`; tables and figures are across the page.
- **`heimdall.sty` has a part per engine:** lualatex, fontspec with TeX Gyre and Latin Modern by file, unicode-math, a character a font lacks taken from Latin Modern Math or DejaVu Sans (nothing declared); pdflatex, fontenc, inputenc and each character it cannot set declared.
- **Your notes** (D18) are the work dir's `notes/<document>/<section>.tex`, copied in at each build; `main.tex` inputs `notes/<section>.tex` after its section. The project's manifest (`.heimdall-manifest`) lists what Heimdall wrote: it rewrites only those, removes one a new build no longer writes (a dropped section's file), and refuses to write over a file it did not write (`documents/project.py`).
- **latexmk is the one typesetter** (`documents/typeset.py`): `latexmk -lualatex` or `-pdf`, nonstop, halting at the first error, under `SOURCE_DATE_EPOCH` and `FORCE_SOURCE_DATE` when given a time, so the same input gives the same PDF bytes. A failure is the log's first error with its line. Each section's page is read from the `.aux`. The report, a sheet's grid and the old summary run pdflatex through it too; nothing calls pdflatex itself.
- **`heimdall u-env stack doctor`** has a `tex` row for latexmk and each engine (its version), and one for each engine's packages and files by kpsewhich (`typeset.NEEDS`), saying where a missing one comes from. **`heimdall utils check`** warns, never fails, where an errand's summary is a PDF and its engine lacks something: the summary is its web page alone. `recipes/settings.toml`'s apt list gains `latexmk`, `texlive-luatex` and the fonts `heimdall.sty` names.
- **Heimdall's own TeX Live** (round 43 P6): `recipes/texlive.toml` names the release, the repository, the scheme (`scheme-infraonly`) and the packages: both engines, latexmk, the fonts and what `heimdall.sty` and a sheet's grid load. `python3 recipes/texlive.py install` installs it from the installer you fetched into `<forge>/downloads/texlive/` (a download is asked), into `<stack>/texlive/<year>/`, with no docs or sources and nothing written outside it; its log is `<forge>/logs/texlive.log`. `python3 recipes/texlive.py check` finds each file `documents/typeset.py` needs. 2026's is 98 packages, 44.5 MB fetched, about 200 MB installed.
- **Heimdall's TeX comes first:** `gjallarhorn.sh` puts the newest `<stack>/texlive/<year>/bin/<arch>/` before the system's on PATH, and the doctor's `tex` row `in use` names which TeX latexmk is, Heimdall's or the system's, and says when Heimdall's is there but not first. Without it, the system's TeX, as before.
- **The same input, the same bytes, under either engine:** lualatex's PDF carries its own `/ID` (from the document's id, title and stamp), not LuaTeX's, made from the file's path.

## No longer holds

- pdflatex is called by the report (twice), a sheet's grid and the summary (three times): latexmk runs it.
- A colour by a name Matplotlib knows is set in TeX: only `white` and `black` are, any other refused naming them.

## Decisions

- **V598** latexmk is the one typesetter; lualatex by default, pdflatex an option; a document's TeX is a project of named files, and Heimdall writes only its manifest's. Gave up: pdflatex called directly, as many times as each caller guessed; one generated .tex file nobody could keep notes in.

## Stable pages need

- fresh-machine: latexmk and the LuaTeX package on the system's list, or Heimdall's own TeX Live (`recipes/texlive.py`); the doctor's `tex` rows.
- reports: report.pdf typeset by latexmk.
- environment: `heimdall_env.sh` puts Heimdall's TeX Live's `bin/` first when it is there.
- verify: the doctor's `tex` rows, `in use` first.
