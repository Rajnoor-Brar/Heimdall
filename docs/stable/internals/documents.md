---
id: documents
summary: the documents engine inside: one tree from TOML presets, blocks, recipes, layout, prose; the TeX project, latexmk, Heimdall's TeX Live; the web shell, heimdall.js
code: framework/documents/model.py, framework/documents/build.py, framework/documents/prose.py, framework/documents/tex.py, framework/documents/project.py, framework/documents/typeset.py, framework/documents/html.py, framework/documents/web/heimdall.js, framework/schemas/documents.toml, recipes/texlive.py
---

# The documents engine

`framework/documents/` makes every document Heimdall writes: a set's [summary](../guide/plots-summary.md) and a [report](../guide/reports.md) are its presets. It has `stats/`'s standing: the standard library, jinja2, numpy, `stats` and `core.primitives.errors` only (test_imports). A look is painted and text measured by `painter/figures/scale.py`'s `Scale`, since the engine may not import matplotlib. Every key: [documents keys](../../reference/documents.md).

## A document is a tree

Front blocks (a title, the contents), then **parts**, each of **sections**, each a flow of **blocks**; appendices are parts lettered A, B. A section's anchor is its id, a part's `part-<id>`. One tree is walked by two renderers, TeX and HTML.

**Twelve block kinds** (`model.BLOCKS`), each with an id (`<section>.<n>` unless given), `only` (both, `html`, `pdf`) and `when`:

| Kind | What it shows |
|---|---|
| `title`, `contents` | the front |
| `prose` | a template's text |
| `tiles` | the facts |
| `view` | a stats view by id; `cut`, the PDF's first pages of it |
| `table` | a table by id |
| `record` | the method record |
| `files` | your PDFs or PNGs |
| `raw` | your LaTeX or HTML, for one renderer |
| `pages`, `compare`, `tools` | a set's pages as a grid, a figure across sources, the run's cards: the report's alone, refused elsewhere (`model.REPORT_ONLY`) |

The items a block's data is made of (`Table`, `Row`, `Cell`, `Ranking`, `Text`, `Images`, `Paint`) are `model.py`'s. Each block's fill (`documents/blocks/<kind>.py`) reads what its caller hands it (`blocks.Inputs`) and draws nothing: the views are drawn by the stats stage.

**Presets:** `presets/<name>.toml` names the front and the parts, each a list of section ids; `sections/<id>.toml` holds a section's title, its `ask` template, an optional `note` (the sentence under its title) and its `[[block]]`s. Any key not `schema/documents.toml`'s is refused, naming the known ones.

**A recipe** lays over a preset: `drop`, `add` (`{ section, part, after }`), `include` (another document's section, `summary.marginals`), `order` (parts first), `[layout]` keys and `density`. The summary's is an errand's `[stats.summary]`, the report's its `[report]` and `[report.layout]`.

**`[layout]`:** paper, orientation, margins, columns, density, font, size, header and footer fields, title page, parts, numbering (`part.section`, `section`, `none`), contents depth, lists of figures and tables, a grid's columns a section, the float policy (`here`), and the engine (`lualatex` by default, `pdflatex`). The five densities are `documents.toml`'s `[density.<level>]`.

**`when`** on a section or block: a fact (`baseline`, `detail`, `category_<id>`), `not` one, or a count compared (`varied >= 2`); checked when the tree is built, applied once the set's facts are known. A section or block with nothing to show is left out, and the numbers close up. `build.plan_lines` lists the tree: each part and section numbered, each block's kind, id, inputs, `only`, `when` and the figures it places; no command prints it yet.

## Prose

`documents/prose.py`: templates `templates/<section>/<slot>.j2` (`ask`, `finding`, `reading`, `caveat`), Jinja2 strict (a missing field refused naming the template and the field), in a Markdown subset of our own (paragraphs, `- ` lists, `**bold**`, `*italic*`, `` `code` ``, links) read to TeX and to HTML, each output's specials escaped. `num` formats a number as the tables do; `term("loss")` links its first use in a document to its definition (`terms.toml`); `math(tex, unicode)` is written twice (V377); `method(text, stage)` links a number to its line of the method record; `label(text)` sets a point's label, its `$…$` as mathtext.

**Findings** (`documents/findings.py`): the leader, its loss and the next point's; the varied quantity whose values spread the loss most; the leader's worst observable. Each is the ranking's own number, linked to the method line that made it, never restated.

## The TeX

A document's TeX is a **project** of named files (`documents/tex.py`), compiled by latexmk in its folder:

| File | What it is |
|---|---|
| `main.tex` | the front, each part's title, each section `\input` in the tree's order |
| `heimdall.sty` | the look and the layout, from `latex/heimdall.sty.j2`: a part per engine |
| `sections/NN_<id>.tex`, `tables/<block>.tex`, `back.tex` | the sections, their tables, the notes and terms |
| `latexmkrc`, `figures/` | latexmk's settings; a relative link to the views' folder |
| `notes/<section>.tex` | your notes, from the work dir's `notes/<document>/<section>.tex`, input after their section |

`\hdPart` and `\hdSection` set the tree's numbers, not LaTeX's; each is labelled by its anchor and is a line of the contents, which are the PDF's bookmarks. Two columns (`[layout] columns = 2`) set the prose in `multicols`; tables and figures run across the page. Under lualatex, `heimdall.sty` takes fontspec with TeX Gyre and Latin Modern by file and unicode-math, a character a font lacks from Latin Modern Math or DejaVu Sans; under pdflatex, fontenc and inputenc, each character it cannot set declared. Only `white` and `black` are colours by name; any other is refused, naming them.

**The manifest** (`.heimdall-manifest`, `documents/project.py`) lists what Heimdall wrote: it rewrites only those, removes one a new build no longer writes, and refuses to write over a file it did not write.

**latexmk is the one typesetter** (`documents/typeset.py`): `latexmk -lualatex` or `-pdf`, nonstop, halting at the first error, under `SOURCE_DATE_EPOCH` and `FORCE_SOURCE_DATE` when given a time; lualatex's PDF carries its own `/ID` (from the document's id, title and stamp), so the same input gives the same bytes under either engine. A failure is the log's first error with its line. Each section's page is read from the `.aux`. A sheet's grid runs through it too; nothing calls pdflatex itself.

**What it needs:** `typeset.NEEDS`, each engine's programs, packages and files. `heimdall u-env stack doctor` has a `tex` row, `in use` first (which TeX latexmk is, Heimdall's or the system's, and when Heimdall's is there but not first), then latexmk and each engine with its version, and each engine's files by kpsewhich, saying where a missing one comes from. `heimdall utils check` warns, never fails, where an errand's summary is a PDF and its engine lacks something.

**Heimdall's own TeX Live:** `recipes/config/texlive.toml` names the release, the repository, the scheme (`scheme-infraonly`) and the packages: both engines, latexmk, the fonts and what `heimdall.sty` and a sheet's grid load. `python3 recipes/texlive.py install` installs it from the installer fetched into `<forge>/downloads/texlive/` (a download, asked) into `<stack>/texlive/<year>/`, no docs or sources and nothing outside it, logging to `<forge>/logs/texlive.log`; `check` finds each file `typeset.py` needs. `gjallarhorn.sh` puts the newest `<stack>/texlive/<year>/bin/<arch>/` first on PATH; without it, the system's TeX.

## The web page

`documents/html.py` writes every page Heimdall writes into one **shell** (`web/shell.html.j2`, V601), by kind: `document` (a summary, a report), `gallery` (a set's pages, `plots/<set>/index.html`; the sets' index, `plots/index.html`) and `explorer`. Breadcrumbs and the set's links over it (pages ↔ summary ↔ explorer, `stats_pages.set_links`), Heimdall's revision, the date and the stamp under it, light and dark following the system with a toggle. The CSS (`web/style.css.j2`, from the look's colours) and `web/heimdall.js` are inlined: a page is whole but for its figures.

A document's contents are a sidebar of the tree's numbers, each section linked to its anchor and its page in the PDF. Figures are SVG, PNG past `[web] svg_max_kb` (400), each linked to its PDF, SVG, PNG and CSV; a view cut in the PDF is whole on the page, saying so. A table carries `data-sort`. A gallery is a section a batch, each page its SVG or PNG (an embedded PDF when it has neither) linked to its formats; a gallery written before its set was measured links its summary once drawn again.

**`heimdall.js`**: one classic script, no library, behaviours by data attribute: `data-sort` (numbers as numbers, blanks last, bands kept, pinned rows last), `data-toc` (the section being read, folding), `data-figure` (S, M, L, remembered a page), `data-keys` (← → between sections), `data-theme`, `data-copy`; stored choices read inside `try`. It holds the explorer's chain too: `overCategories`, `overObjects` (the power means by their registry names), `reweigh` and `rank`. Node tests it (`tests/js/`, run from `test_documents_js` when node is on PATH): the explorer's against chains Python ranks now, the same order, ranks and losses to 1e-12 relative.
