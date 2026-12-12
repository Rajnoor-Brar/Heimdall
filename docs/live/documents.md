---
id: live-documents
summary: the documents engine (round 43): a document is one tree built from TOML presets and walked by a TeX and an HTML renderer; the summary and the report (round 57) are its presets
affects: plots-summary, plots-statistics, outputs, decisions-plots, settings-plot, docs-system, fresh-machine, reports
issue: none
code: framework/documents/__init__.py, framework/documents/model.py, framework/documents/build.py, framework/documents/prose.py, framework/documents/html.py, framework/documents/web/heimdall.js, framework/schema/documents.toml, framework/documents/blocks/__init__.py, framework/documents/findings.py, framework/plot/figures/summary_engine.py, framework/documents/cards.py, framework/runner/report_fill.py, framework/documents/presets/report.toml, framework/schema/report.toml
---

# Documents (live)

## Now holds

The TeX side (the project, latexmk, Heimdall's TeX Live) is [documents-tex](documents-tex.md). The galleries: [documents-web](documents-web.md).

- **`framework/documents/`** is the documents engine, of `stats/`'s standing: the standard library, jinja2, numpy, `stats` and `runner.errors` only (test_imports).
- **A document is a tree:** front blocks (a title, the contents), then parts, each of sections, each a flow of blocks; appendices are parts lettered A, B. A section's anchor is its id, a part's `part-<id>`.
- **Twelve block kinds** (`model.BLOCKS`), each with an id (`<section>.<n>` unless given), `only` (both, `html`, `pdf`) and `when`: `title`, `contents`, `prose` (a template), `tiles` (the facts), `view` (a stats view by id; `cut`, the PDF's first pages), `table` (a table by id), `record` (the method record), `files` (your PDFs or PNGs), `raw` (your LaTeX or HTML, for one renderer), and the report's `pages`, `compare`, `tools`, refused in any other document.
- **The items** a block's data is made of (`Table`, `Row`, `Cell`, `Ranking`, `Text`, `Images`, `Paint`) are `documents/model.py`'s; a look is painted and text measured by `plot/figures/scale.py`'s `Scale` (round 57: it needs matplotlib, which `documents/` may not import), and `plot/figures/document.py` is gone.
- **Presets:** `presets/<name>.toml` names the front and the parts, each a list of section ids; `sections/<id>.toml` holds a section's title, its `ask` template and its `[[block]]`s. Every key is `framework/schema/documents.toml`'s (generated: `docs/reference/documents.md`); any other is refused naming the known ones.
- **A recipe** lays over a preset: `drop`, `add` (`{ section, part, after }`), `include` (another document's section, `summary.marginals`), `order` (parts first), `[layout]` keys and `density`. The summary's recipe is an errand's `[stats.summary]`, checked as the errand is read.
- **`[layout]`:** paper, orientation, margins, columns, density, font, size, header and footer fields, title page, parts, numbering (`part.section`, `section`, `none`), contents depth, lists of figures and tables, the grid's columns per section, the float policy (`here`), the engine (`lualatex` by default, `pdflatex`). The five densities moved from `latex.toml` to `documents.toml`'s `[density.<level>]`.
- **`when`** on a section or block: a fact (`baseline`, `detail`, `category_<id>`), `not` one, or a count compared (`varied >= 2`); checked when the tree is built, applied when the set's facts are known. A section with nothing to show is left out and the numbers close up.
- **`--plan`** prints the tree (`build.plan_lines`): parts and sections numbered, each block's kind, id, inputs, `only` and `when`, and the figures it places.
- **Prose** (`documents/prose.py`): templates `templates/<section>/<slot>.j2` (`ask`, `finding`, `reading`, `caveat`), Jinja2 strict (a missing field refused naming the template and the field), in a Markdown subset of our own (paragraphs, `- ` lists, `**bold**`, `*italic*`, `` `code` ``, links) read to TeX and to HTML, each output's specials escaped and anything else text. `num` formats a number as the summary does; `term("loss")` links its first use in a document to its definition (`terms.toml`); `math(tex, unicode)` is written twice (V377); `method(text, stage)` links a number to its line of the method record; `label(text)` sets a point's label, its `$…$` mathtext, as the tables do.
- **The web page** (`documents/html.py`): one page in the one shell (`web/shell.html.j2`, kind `document`): breadcrumbs and the set's links over it, Heimdall's version, the date and the stamp under it, light and dark following the system with a toggle. The CSS (`web/style.css.j2`, from the look's colours) and `web/heimdall.js` are inlined: self-contained but for its figures. The contents are a sidebar of the tree's numbers, each section linked to its anchor and to its page in the PDF. A section with nothing to show is left out. Figures are SVG, PNG past `[web] svg_max_kb` (400), each linked to its PDF, SVG, PNG and CSV; a view cut in the PDF is whole on the page, saying so. The item renderers (table, ranking, text, images) moved from `plot/figures/webpage.py` (gone in round 57); a table carries `data-sort`.
- **`heimdall.js`**: one classic script, no library; behaviours by data attribute: `data-sort` (numbers as numbers, blanks last, bands kept, pinned rows last), `data-toc` (the section being read, folding), `data-figure` (S, M, L, remembered per page), `data-keys` (← → between sections), `data-theme`. Stored choices are read inside `try`. Its logic is tested by Node (`tests/js/heimdall.test.js`, run from `test_documents_js` when node is on PATH).

- **The summary is the `summary` preset** (`plot/figures/summary_engine.py`'s `summary_files`): the errand's `[stats.summary]` laid over it, kept for the set's facts, filled from the set (`summary_inputs`: its tables by the preset's ids, the views' figures as the stats stage lists them, the method record a stage, the findings, the tiles), the web page `summary.html` written whatever the formats, then its TeX project in the set's working folder, `summary/`. Results first: Overview, Marginals, Where it goes wrong, Trade-offs, Categories, then the Method; each metric in detail an appendix. No title page by default.
- **Each block's fill** (`documents/blocks/<kind>.py`) reads what the caller hands it (`blocks.Inputs`) and draws nothing: the views are drawn by the stats stage. A block with nothing to show is left out, and a section with nothing but prose with it.
- **The findings** (`documents/findings.py`): the leader, its loss and the next point's; the varied quantity whose values spread the points' loss most; the leader's worst observable. Each is the ranking's own number, each linked to the method record's line that made it.
- **The summary's typesetting** is one latexmk job in its project, its stamp the project's files (your notes too), the engine and the documents' code (`statstable.DOCUMENT_CODE`, beside `NUMBERS_CODE` and `DRAWING_CODE`, each file of `documents/` in one); once done, the web page is written again, each section linked to its PDF page. The PDF is `summary/main.pdf`, copied to `summary.pdf` when `pdf` is a format.
- **Without lualatex's TeX** and with no engine chosen in `[stats.summary.layout]`, the summary is typeset by pdflatex, said once; without either, the web page alone, said.

- **The report is the `report` preset** (round 57; `presets/report.toml`): an Overview (the tiles, what was run), then Results, Pages, Compare and Tools as parts, the method record and your files as appendices; numbered `part.section`, no title page. `heimdall u-res report` still finds its sources, reads its recipe and draws what a source lacks (`report_sources`, `report_plan`); `runner/report_fill.py` turns the plan into the tree and its inputs, and the engine renders it: `index.html`, and a TeX project in `tex/` (its `figures` linked to the report's), typeset by latexmk into `report.pdf`. A rebuild with the same files, engine and stamps typesets nothing.
- **The default report** (a recipe naming no sections) is the preset's: Results are the summary's own sections (`overview`, `marginals`, `best-by-value`) of each measured set, by id, each section's ids and tables prefixed by its source; then the totality set's pages; then the tools, last (`context = "first"` puts them first, as a recipe's are by default). An included section leaves its tiles to the Overview.
- **A report's `include`** names summary sections by id (`summary.marginals`) for a set; the blocks `pages` (a set's pages, as a grid), `compare` (a figure across sources) and `tools` (the run's cards) are the report's alone, refused in any other document. A grid's figures carry their head (the page's facts) and caption; a card's options are highlighted as `documents/cards.py` reads them.
- **`[report.layout]`** is the report's look (round 57): the documents' `[layout]` keys over the report preset's, and two of its own, `accent` (`#rrggbb`, palettes.toml's `[report]` accent by default) and `figure_columns` (a grid's when its section names none; the density's by default). `[report]`'s `font`, `size`, `accent`, `density`, `columns` and `contents` are refused, each naming its new key (`config_check.REPORT_LAYOUT`; `contents = false` is `contents_depth = 0`), and `forge/rewrites/stats_forms.py` rewrites them. The report's statistics keep palettes.toml's `[report]` colours (`report.report_look`).
- **A section may carry a `note`**, the sentence under its title (a report's reason for an optional section).

- **The summary's typesetting follows every view it shows**, the web page's own too, so its page, written again once the PDF is typeset, links each figure's formats however the pass ran.

## No longer holds

- The summary's TeX is one generated `summary.tex`, typeset by pdflatex three times; `typeset.summary` wrote it.

- `[stats.summary]` holds `density` alone: it is a recipe.
- `latex.toml` holds the densities.
- `[report]` holds the report's look keys: `font`, `size`, `accent`, `density`, `columns`, `contents`.
- The report has its own model and writers: `summary_model.summary_model` (ordered by `QUESTIONS`), `plot/figures/document.py`, `typeset.py`, `webpage.py`, `runner/report_place.py`, `report_tex.py`, `report_html.py`, `viewer.py`.

## Decisions

- **V597** A document is one tree built from TOML presets and walked by two renderers, TeX and HTML; the summary and (round 57) the report are presets of it. Gave up: two pipelines, each walking a structure of its own.
- **V599** The summary is a preset of the documents engine, results first, the method last; its findings are computed from the analyses' tables, never restated. Gave up: a summary laid out in code (`QUESTIONS`), its sentences written beside the numbers they read.
- **V600** The report is a preset of the documents engine, results first; its sources, recipes and drawing stay the report command's. Gave up: the report's own model, placer and two writers (`report_place`, `report_tex`, `report_html`), its tools first and its leaderboard a table of its own.

## Stable pages need

- plots-summary: the summary as a preset, its recipe in `[stats.summary]`.
- docs-system: `docs/reference/documents.md`, generated from `schema/documents.toml`.
- glossary: document (a tree of parts, sections and blocks, built from a preset), part, section, block, preset (`presets/<name>.toml`), recipe (what lays over a preset: `[stats.summary]`), finding (a template's sentence of the set's numbers, each linked to its method line).
- reports: the report as the `report` preset, results first (its default: the summary's `overview`, `marginals` and `best-by-value` of each measured set, pages, compare, tools last); `include`; `[report.layout]` and the old keys' moves; `tex/` and `index.html`.
- extending: the summary's code is `summary_engine.py` (the engine's side) and `summary_model.py` (the table builders), `scale.py` (the look painted and measured); `summary_model()`, `typeset.py`, `webpage.py` and `document.py` are gone (round 57).
