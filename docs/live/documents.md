---
id: live-documents
summary: the documents engine (round 43): a document is one tree built from TOML presets and walked by a TeX and an HTML renderer; the summary is its preset
affects: plots-summary, plots-statistics, outputs, decisions-plots, settings-plot, docs-system, fresh-machine, reports
issue: none
code: framework/documents/__init__.py, framework/documents/model.py, framework/documents/build.py, framework/documents/prose.py, framework/documents/html.py, framework/documents/web/heimdall.js, framework/documents/tex.py, framework/documents/latex/heimdall.sty.j2, framework/documents/project.py, framework/documents/typeset.py, framework/schema/documents.toml, framework/documents/blocks/__init__.py, framework/documents/findings.py, framework/plot/figures/summary_engine.py
---

# Documents (live)

## Now holds

- **`framework/documents/`** is the documents engine, of `stats/`'s standing: the standard library, jinja2, numpy, `stats` and `runner.errors` only (test_imports).
- **A document is a tree:** front blocks (a title, the contents), then parts, each of sections, each a flow of blocks; appendices are parts lettered A, B. A section's anchor is its id, a part's `part-<id>`.
- **Twelve block kinds** (`model.BLOCKS`), each with an id (`<section>.<n>` unless given), `only` (both, `html`, `pdf`) and `when`: `title`, `contents`, `prose` (a template), `tiles` (the facts), `view` (a stats view by id; `cut`, the PDF's first pages), `table` (a table by id), `record` (the method record), `files` (your PDFs or PNGs), `raw` (your LaTeX or HTML, for one renderer), and round 57's `pages`, `compare`, `tools`, refused in this round's documents naming round 57.
- **The items** a block's data is made of (`Table`, `Row`, `Cell`, `Ranking`, `Text`, `Images`, `Paint`) are `documents/model.py`'s; `plot/figures/document.py` re-exports them until round 57.
- **Presets:** `presets/<name>.toml` names the front and the parts, each a list of section ids; `sections/<id>.toml` holds a section's title, its `ask` template and its `[[block]]`s. Every key is `framework/schema/documents.toml`'s (generated: `docs/reference/documents.md`); any other is refused naming the known ones.
- **A recipe** lays over a preset: `drop`, `add` (`{ section, part, after }`), `include` (another document's section, `summary.marginals`), `order` (parts first), `[layout]` keys and `density`. The summary's recipe is an errand's `[stats.summary]`, checked as the errand is read.
- **`[layout]`:** paper, orientation, margins, columns, density, font, size, header and footer fields, title page, parts, numbering (`part.section`, `section`, `none`), contents depth, lists of figures and tables, the grid's columns per section, the float policy (`here`), the engine (`lualatex` by default, `pdflatex`). The five densities moved from `latex.toml` to `documents.toml`'s `[density.<level>]`.
- **`when`** on a section or block: a fact (`baseline`, `detail`, `category_<id>`), `not` one, or a count compared (`varied >= 2`); checked when the tree is built, applied when the set's facts are known. A section with nothing to show is left out and the numbers close up.
- **`--plan`** prints the tree (`build.plan_lines`): parts and sections numbered, each block's kind, id, inputs, `only` and `when`, and the figures it places.
- **Prose** (`documents/prose.py`): templates `templates/<section>/<slot>.j2` (`ask`, `finding`, `reading`, `caveat`), Jinja2 strict (a missing field refused naming the template and the field), in a Markdown subset of our own (paragraphs, `- ` lists, `**bold**`, `*italic*`, `` `code` ``, links) read to TeX and to HTML, each output's specials escaped and anything else text. `num` formats a number as the summary does; `term("loss")` links its first use in a document to its definition (`terms.toml`); `math(tex, unicode)` is written twice (V377); `method(text, stage)` links a number to its line of the method record; `label(text)` sets a point's label, its `$…$` mathtext, as the tables do.
- **The web page** (`documents/html.py`): one page in the one shell (`web/shell.html.j2`, kind `document`): breadcrumbs and the set's links over it, Heimdall's version, the date and the stamp under it, light and dark following the system with a toggle. The CSS (`web/style.css.j2`, from the look's colours) and `web/heimdall.js` are inlined: self-contained but for its figures. The contents are a sidebar of the tree's numbers, each section linked to its anchor and to its page in the PDF. A section with nothing to show is left out. Figures are SVG, PNG past `[web] svg_max_kb` (400), each linked to its PDF, SVG, PNG and CSV; a view cut in the PDF is whole on the page, saying so. The item renderers (table, ranking, text, images) moved from `plot/figures/webpage.py`, which reads them from here; a table carries `data-sort`.
- **`heimdall.js`**: one classic script, no library; behaviours by data attribute: `data-sort` (numbers as numbers, blanks last, bands kept, pinned rows last), `data-toc` (the section being read, folding), `data-figure` (S, M, L, remembered per page), `data-keys` (← → between sections), `data-theme`. Stored choices are read inside `try`. Its logic is tested by Node (`tests/js/heimdall.test.js`, run from `test_documents_js` when node is on PATH).
- **The TeX** (`documents/tex.py`): a document is a project of named files latexmk compiles in its folder: `main.tex` (the front, each part's title, each section `\input` in the tree's order), `heimdall.sty` (the look and the layout, from `latex/heimdall.sty.j2`), `sections/NN_<id>.tex`, `tables/<block>.tex`, `back.tex` (the notes and terms), `latexmkrc`, and `figures/`, a relative link to the views' folder. `\hdPart` and `\hdSection` set the tree's numbers, not LaTeX's; each is labelled by its anchor and is a line of the contents, which are the PDF's bookmarks. A part's title heads its first section's page. The item renderers (table, ranking, text, images), the escaper and the densities moved from `plot/figures/typeset.py` and `layout.py`, which read them from here; their TeX is unchanged (`tests/golden/documents/`). Two columns (`[layout] columns = 2`) set the prose in `multicols`; tables and figures are across the page.
- **`heimdall.sty` has a part per engine:** lualatex, fontspec with TeX Gyre and Latin Modern by file, unicode-math, a character a font lacks taken from Latin Modern Math or DejaVu Sans (nothing declared); pdflatex, fontenc, inputenc and each character it cannot set declared.
- **Your notes** (D18) are the work dir's `notes/<document>/<section>.tex`, copied in at each build; `main.tex` inputs `notes/<section>.tex` after its section. The project's manifest (`.heimdall-manifest`) lists what Heimdall wrote: it rewrites only those, removes one a new build no longer writes (a dropped section's file), and refuses to write over a file it did not write (`documents/project.py`).
- **latexmk is the one typesetter** (`documents/typeset.py`): `latexmk -lualatex` or `-pdf`, nonstop, halting at the first error, under `SOURCE_DATE_EPOCH` and `FORCE_SOURCE_DATE` when given a time, so the same input gives the same PDF bytes. A failure is the log's first error with its line. Each section's page is read from the `.aux`. The report, a sheet's grid and the old summary run pdflatex through it too; nothing calls pdflatex itself.
- **`heimdall u-env stack doctor`** has a `tex` row for latexmk and each engine (its version), and one for each engine's packages and files by kpsewhich (`typeset.NEEDS`), saying where a missing one comes from. **`heimdall utils check`** warns, never fails, where an errand's summary is a PDF and its engine lacks something: the summary is its web page alone. `recipes/settings.toml`'s apt list gains `latexmk`, `texlive-luatex` and the fonts `heimdall.sty` names.

- **The summary is the `summary` preset** (`plot/figures/summary_engine.py`'s `summary_files`): the errand's `[stats.summary]` laid over it, kept for the set's facts, filled from the set (`summary_inputs`: its tables by the preset's ids, the views' figures as the stats stage lists them, the method record a stage, the findings, the tiles), the web page `summary.html` written whatever the formats, then its TeX project in the set's working folder, `summary/`. Results first: Overview, Marginals, Where it goes wrong, Trade-offs, Categories, then the Method; each metric in detail an appendix. No title page by default.
- **Each block's fill** (`documents/blocks/<kind>.py`) reads what the caller hands it (`blocks.Inputs`) and draws nothing: the views are drawn by the stats stage. A block with nothing to show is left out, and a section with nothing but prose with it.
- **The findings** (`documents/findings.py`): the leader, its loss and the next point's; the varied quantity whose values spread the points' loss most; the leader's worst observable. Each is the ranking's own number, each linked to the method record's line that made it.
- **The summary's typesetting** is one latexmk job in its project, its stamp the project's files (your notes too), the engine and the documents' code (`statstable.DOCUMENT_CODE`, beside `NUMBERS_CODE` and `DRAWING_CODE`, each file of `documents/` in one); once done, the web page is written again, each section linked to its PDF page. The PDF is `summary/main.pdf`, copied to `summary.pdf` when `pdf` is a format.
- **Without lualatex's TeX** and with no engine chosen in `[stats.summary.layout]`, the summary is typeset by pdflatex, said once; without either, the web page alone, said.

- **The report keeps the old model until round 57:** `plot/figures/document.py`, `typeset.py` (`document`, `preamble`), `webpage.py` (`render`) and `summary_model.summary_model`, its tables ordered by `summary_model.QUESTIONS`. The summary uses none of them.

## No longer holds

- The summary's TeX is one generated `summary.tex`, typeset by pdflatex three times; `typeset.summary` wrote it.

- `[stats.summary]` holds `density` alone: it is a recipe.
- `latex.toml` holds the densities.
- pdflatex is called by the report (twice), a sheet's grid and the summary (three times): latexmk runs it.
- A colour by a name Matplotlib knows is set in TeX: only `white` and `black` are, any other refused naming them.

## Decisions

- **V597** A document is one tree built from TOML presets and walked by two renderers, TeX and HTML; the summary and (round 57) the report are presets of it. Gave up: two pipelines, each walking a structure of its own.
- **V599** The summary is a preset of the documents engine, results first, the method last; its findings are computed from the analyses' tables, never restated. Gave up: a summary laid out in code (`QUESTIONS`), its sentences written beside the numbers they read.
- **V598** latexmk is the one typesetter; lualatex by default, pdflatex an option; a document's TeX is a project of named files, and Heimdall writes only its manifest's. Gave up: pdflatex called directly, as many times as each caller guessed; one generated .tex file nobody could keep notes in.

## Stable pages need

- plots-summary: the summary as a preset, its recipe in `[stats.summary]`.
- docs-system: `docs/reference/documents.md`, generated from `schema/documents.toml`.
- fresh-machine: latexmk and the LuaTeX package on the system's list; the doctor's `tex` rows.
- reports: report.pdf typeset by latexmk.
