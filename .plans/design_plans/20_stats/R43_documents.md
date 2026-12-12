# Round 43 · Documents: the summary, its web pages, the report

[Plan](00_Plan.md). The developer's, 2026-12-03: the summary, its HTML and JS and the report designed from the ground up, with default layouts from presets, prose from section presets, and a proper contents. Decided 2026-12-04: D2–D6, D9–D22 (D19 without Overleaf), T1. Overleaf is out (D7, D8 dropped): latexmk is the core tool. Written in full as an implementation round when round 42 closes (R5). The data rules that bind every round (D1, D3, D5) are in [00_Plan](00_Plan.md) § Data, not code; the looks are in [R41](R41_drawing.md) § Looks; drawing in parallel is in R41.

**Corrected 2026-12-12 (round 43's P0.3):** steps E-1 to E-5 and E-4b are implementation round 43 (its record in [Notes](../../Notes.md#round-43-documents-the-engine-and-the-summary-2026-12-12-stages-3-to-5)) (W1, W2), E-6 to E-8 round 57. Since this page was written: the set's folder is round 53's (`statistics/<set>/` holding `numbers/`, `views/` and the summary; `figures/<view>.*` below is superseded, round 43's D2); a view is one PDF of pages, its CSV naming them (round 52); Jinja2 and Node are in the base (round 44's P1.0). The rest stands as decided.

## The documents, from the ground up

### What is wrong today (checked)

- **Two pipelines for one job:**
  - the summary: `plot/figures/typeset.py` (571 lines), `document.py` (235), `webpage.py` (315), `summary_model.py`, `summary_tables.py`;
  - the report: `runner/report*.py`, about 2,500 lines.

  They share only the preamble (V371). The report embeds the summary's parts under names of its own (`stats = ["leaderboard", "category:…"]`, `report_sources.HEADLINE`).
- **Layout lives in code:** the preamble and the CSS are strings in `.py` files. The prose is Python strings spread across the modules.
- **The contents:** a flat `\tableofcontents`, drawn only when there is more than one section. The web page builds navigation of its own.
- **Each renderer walks its own structure,** so the PDF and the web page can drift apart.

**Corrected while honing (checked 2026-12-03).** The bullet above holds for the report, not for the summary.
- **The summary already has one model and two renderers:** `plot/figures/document.py` (a `Document` of `Section`s of `Table`, `Ranking`, `Text` and `Images`, each item `only` on html or pdf) is walked by `typeset.py` and by `webpage.py`. The engine widens this model; it doesn't start from nothing.
- **The report has no model of its own:** `report_place` lays out a `Plan`, and `report_tex` and `report_html` each walk it.
- **The summary's PDF holds no figure:** an `Images` item is the web page's alone (round 34). Its rankings are drawn as TeX rules. The new summary puts the views in the PDF.
- **Four HTML writers, not two:**
  - `webpage.py`: the summary, with inline CSS and script, one self-contained page (V199);
  - `viewer.py`: a set's plots `index.html`, and the report's `index.html` (V208), with its own `STYLE` and script, light and dark;
  - `plot.py:180` and `:438`: more CSS;
  - `knowledge_site.html`: the docs' site, out of scope here.
- **TeX is cheap and rasterising isn't:** on a test's 10-page summary, pdflatex takes 0.25 s a run and poppler 2.0 s for the pages ([R41](R41_drawing.md), measured).
- **Today's preamble is pdflatex's alone:** lualatex stops at `\DeclareUnicodeCharacter`. D11 therefore means a preamble with a part per engine (inputenc and fontenc for pdflatex, fontspec for lualatex), not a switch of command.
- **Jinja2 is not in the base** (`import jinja2` fails in the base's Python 3.12.15). D4 adds it.

### One model, two renderers

- **A document is a tree:** document → parts → sections → blocks. It is built from TOML (a preset, with the recipe laid over it) and filled from the stat set's tables (stats) or the Runs' records (report). It is checked before anything is drawn. `--plan` prints the tree, its counts and the figures it will draw.
- **Blocks (12):**

  | Block | What it shows |
  |---|---|
  | `title` | the title page |
  | `contents` | the contents |
  | `prose` | a template |
  | `tiles` | the facts |
  | `view` | a stats view, by id |
  | `table` | a table form, by id |
  | `record` | the method record |
  | `pages` | a set's plot pages, as a grid |
  | `compare` | a compare figure's pages |
  | `tools` | what the tools were given |
  | `files` | your own PDF or PNG files |
  | `raw` | your own LaTeX or HTML, for one renderer only |

- **Two renderers, one walk:** LaTeX (the PDF, by latexmk) and HTML. A block renders in both, or says why not (`raw`). The PNG and SVG page copies are still made by poppler (V373).
- **The summary and the report are presets of the one engine:**
  - `documents/summary.toml` runs over one stat set;
  - `documents/report.toml` runs over sources.

  A report's statistics sections include the summary's by id (`include = "summary.marginals"`). There is one set of section ids and no second vocabulary: `report_sources.HEADLINE` is retired.

### Layout from TOML

`documents/<name>.toml`'s `[layout]` holds:
- paper and orientation;
- margins and columns;
- density: today's five levels, moved here from `latex.toml`;
- fonts, from the documents' looks (R41 § Looks);
- header and footer: their fields (title, section, page N of M, date, Heimdall's version);
- the title page: on or off, and its fields;
- parts: on or off;
- numbering: sections 1.2.3, figures by section;
- contents depth;
- lists of figures and of tables (off by default);
- the figure grid's columns, per section kind;
- the float policy: here, not floating;
- the TeX engine (D11).

Every key is in a schema and in the reference docs.

### The summary's organisation

The default proposed below is numbered, with a page break before each part. The results come first and the method last; today it is the other way round. Decided: D6.

0. Title page; contents.
1. **Overview:** the facts as tiles; `leaderboard` and its table; `ranks`; the reading key.
2. **Marginals:** `marginals` and its tables; `parallel`; `profile`; `duet_overview`; `duet` and `duet_matrix`; `sensitivity`; best by value.
3. **Where it goes wrong:** `strata` (10 in the PDF, all on the web page); `consensus`.
4. **Trade-offs:** `pareto`; `correlations`.
5. **Categories:** a section per category, with its question, its metrics' lines and its ranking.
6. **Method:** how the numbers are made (the record); the notes.

**Appendices:** each metric in detail (with `detail` on); every observable's strata (web page); the files.

### The contents

- **Built from the tree,** not left to LaTeX alone: numbered parts, sections and subsections to the configured depth.
- **PDF:** `\tableofcontents`, plus hyperref bookmarks mirroring the tree.
- **Web page:** a sidebar with the same numbers, highlighting the section being read as you scroll.
  - Each section's anchor is its id, not its title, so links survive rebuilds.
  - Each section links to its page in the PDF.
- **Lists of figures and of tables** are optional.

### Building a document

One command, six steps. Each step is checked before the next.

1. **Resolve:** the preset, the recipe over it and the included sections give the tree. Nothing is read yet. `--plan` prints the tree here.
2. **Fill:** each block reads its tables (a stat set's, or a source's records). It returns its data and the figures it needs, as jobs ([R41](R41_drawing.md)).
3. **Draw:** the figures, in the command's one pool, beside every other drawing.
4. **Render:** the HTML page and the TeX project, in the parent, from the one tree.
5. **Typeset:** one `latexmk` job, then a rasterising job per page.
6. **Stamp:** each block's stamp hashes:
   - its preset;
   - its inputs' stamps;
   - its look's resolved values;
   - the engine's code.

   A rebuild fills, draws and renders again only the blocks whose stamp changed, as the report does today for its figures. Typesetting runs again if any block changed.

### The engine's code

`framework/documents/`, beside `stats/` and `plot/`:

| Module | What it does | From today's |
|---|---|---|
| `model.py` | the tree: `Document`, `Part`, `Section`, the 12 blocks; `Cell`, `Row`, `Table`, `Ranking` kept | `plot/figures/document.py` |
| `build.py` | a preset and a recipe made a tree: includes, `when`, checks, `--plan` | `report_plan.py`'s sections |
| `blocks/<kind>.py` | each block's `fill`: what it reads, the figure jobs it asks for | `summary_model.py`, `report_place.py` |
| `prose.py` | the Jinja2 environment, the markup, the terms | the prose strings in both pipelines |
| `tex.py` | the walk to a TeX project; `heimdall.sty` from the documents' looks and the layout | `typeset.py`, `report_tex.py` |
| `html.py` | the walk to a page in the one shell | `webpage.py`, `report_html.py`, `viewer.py` |
| `project.py` | the manifest: writing only Heimdall's files, copying the notes in | new |
| `presets/summary.toml`, `presets/report.toml` | the two documents | `presets/default.toml`'s report sections |
| `sections/*.toml`, `templates/*.j2` | the section presets and their prose | new |
| `web/heimdall.js`, `web/shell.html.j2`, `web/style.css.j2` | the one shell | the four HTML writers' strings |

- **The report's own parts stay in `runner/`** (rank 4), now calling the engine:
  - `report_sources.py`: sources and recipes;
  - `report.py`: the command, drawing for itself (V211), `reports/` mirroring `results/`.
- **`summary_tables.py`'s tables** go to the analyses ([R42](R42_stats.md) phase 4). The views (phase 5) draw them.

### A section preset

```toml
# documents/sections/marginals.toml
id    = "marginals"
title = "Marginals"
ask   = "marginals.ask"               # templates/marginals/ask.j2: the question, one sentence

[[block]]
kind = "view"
view = "marginals"                    # the view's own `on` rule decides whether it is drawn

[[block]]
kind     = "prose"
template = "marginals.finding"        # sentences computed from the analyses' tables

[[block]]
kind = "view"
view = "parallel"

[[block]]
kind     = "prose"
template = "marginals.reading"        # how to read the figures: a box in the PDF, folded on the web page
```

A document preset lists its parts and their sections by id. A recipe adds, drops or reorders them, includes another document's section (`include = "summary.marginals"`) and sets `[layout]` keys. The report's recipes of today become this.

### Prose

- **Each section is ask → answer → finding → reading → caveat.** Each slot is optional, and each is a template:
  - **ask:** the question the section answers, one sentence;
  - **answer:** the views and tables;
  - **finding:** what the numbers say for this set;
  - **reading:** how to read the figures;
  - **caveat:** said only when it applies (few points, a vetoed share, an observable all points miss).

  Decided: D14.
- **A finding is computed, never written by hand.** Its sentences come from the analyses' tables. Each number links to its line in the method record, so every number says how it was made.
- **Templates are Jinja2** (D4), strict (StrictUndefined: a missing field is an error, not a blank). Jinja2 supplies the data and the logic; the markup is a small Markdown subset of our own:
  - paragraphs and `- ` lists;
  - `**bold**`, `*italic*`, `` `code` ``, links.

  Our own converter turns it into TeX and into HTML, escaping for each. Terms and maths are macros: `{{ term("loss") }}`, and `{{ math("\\chi^2/N", "χ²/N") }}` (written twice, V377). Decided: D13.

  ```
  {# templates/marginals/finding.j2 #}
  {% for q in quantities if q.spread.significant %}
  - `{{ q.name }}`: the best value is **{{ q.best | num }}**; the {{ term("rank spread") }} across its values is {{ q.spread.width | num }} ranks.
  {% endfor %}
  ```
- **Options weighed:**
  - **LaTeX-first templates, with the HTML made by pandoc.** pandoc is on this machine, but it would become a dependency to build, and our own macros break it.
  - **Full Markdown through pandoc for both outputs:** same objection, and the PDF loses its layout control.
  - **Raw Jinja2 macros for every mark** (`{{ em("x") }}`): no converter to write, but prose becomes hard to read and to write.

  Decided: the Markdown subset over Jinja2 (D13).
- **Terms are defined once,** in `documents/terms.toml` (point, observable, slice, cost…; the glossary's). A term's first use in a document links to its definition, so no section restates one.
- **LaTeX-only or HTML-only text** goes in a `raw` block.

### TeX and latexmk (T1, D18, D19)

- **latexmk is the core tool,** the one way any document is typeset, like poppler for its pages. pdflatex is never called directly again (`layout.pdflatex`'s three runs; `report.py:163`'s).
- **The engine:** lualatex by default, pdflatex an option (D11). `heimdall.sty` has a part per engine: inputenc and fontenc for pdflatex, fontspec for lualatex. Today's preamble stops lualatex at `\DeclareUnicodeCharacter` (checked).
- **Heimdall's own TeX Live** (T1): installed into Himinbjorg by a recipe, as the base is, with `install-tl`, a small scheme and a package list in TOML (the packages `heimdall.sty` uses). The same TeX on the lab PC, an HPC site and macOS gives the same PDF bytes.
  - Its download (a few hundred MB) is named exactly and asked before fetching, in this round.
  - Until it lands, the system's TeX holds: `recipes/settings.toml:73-75`'s apt list gains `latexmk` and the LuaTeX package, and `heimdall doctor` and `check` look for `latexmk`, `lualatex` and each package by `kpsewhich`. Without them: HTML only, and a hint.
- **The TeX of a document,** split for a readable rebuild diff, and to give your notes a place:
  - `main.tex`;
  - `heimdall.sty`: the preamble, from the documents' looks and the layout;
  - `sections/NN_<id>.tex`, one per section, each `\input` by `main.tex`;
  - `figures/` and `tables/*.tex`;
  - `latexmkrc`.
- **Where it lives** (D19): the summary's in the set's cache folder, as today (V372); the report's beside the report, as `report.tex` is today. No zip.
- **Your notes** (D18) live in the work dir, `notes/<document>/<section>.tex`. They can't live beside the summary, because `statistics/<set>/` is cleared at every measure (`measure.py:61`).
  - Each build copies them in.
  - `main.tex` inputs `notes/<section>.tex` after its section when the file exists.
  - Heimdall writes only the files in its manifest, and never a note.

### The web pages

- **One shell for every page Heimdall writes** (D21). Three kinds:
  - **document:** a summary, a report;
  - **gallery:** a set's plot pages, today's `viewer.py`;
  - **explorer:** the live views.

  The shell has a header with breadcrumbs (work dir › assignment › set) and links between a set's pages (plots ↔ summary ↔ explorer). Its footer holds Heimdall's version, the date and the stamp. Light and dark follow the system, with a toggle.
- **A set's folder:**

  ```
  statistics/<set>/
    summary.pdf  summary.html  explorer.html
    figures/<view>.{svg,png,pdf,csv}
    summary/summary_NN.png             # the PDF's pages (V373)
  plots/<set>/index.html               # the gallery
  ```
- **Each page is self-contained apart from its figures** (D15). The CSS (from the documents' looks) and `heimdall.js` are inlined, as `summary.html` is today (V199), so a page can be mailed or opened from anywhere. There is no `assets/` folder to lose. Both add a few KB per page.
- **Figures on the web page are SVG,** falling back to PNG when an SVG passes `[web] svg_max_kb` (default 400 KB, as a scatter of thousands of points would). Each is linked to its PDF, SVG, PNG and CSV. Decided: D17.
- **`heimdall.js`** is one classic script (not a module: browsers refuse module scripts from `file://`), with no library. It is a set of small behaviours, each switched on by a data attribute:

  | Attribute | Behaviour |
  |---|---|
  | `data-sort` | sort a table by a header: numbers as numbers, blanks last, bands kept, pinned rows last (today's) |
  | `data-toc` | the sidebar: the section being read highlighted, and folding |
  | `data-figure` | lazy images; S / M / L size, remembered per page |
  | `data-keys` | ← → between sections (today's viewer) |
  | `data-theme` | the light and dark toggle, remembered |
  | `data-copy` | a snippet copied (the explorer's `[stats.sets]`) |
  | `data-explorer` | the sliders and the live views (V5, V21) |

  Remembered settings are in `localStorage`, each read inside `try`, and a page works the same without them.
- **The explorer's data are embedded in the page,** in `<script type="application/json">`, because browsers refuse `fetch` from a page opened as a `file://`. The JSON is also written beside it, for scripts. This corrects the first draft, which had the page read a JSON file beside it. Decided: D16.
- **The PDF and the web page hold the same sections,** in the same order, with the same numbers, from one tree. Where the PDF cuts (25 rows, 10 strata) the web page holds the rest, and each place says so.
- **Testing:** node isn't on PATH, and Playwright isn't in the base.
  - The HTML is tested from Python: structure, ids, every link resolving, the anchors matching the contents, the embedded JSON parsing.
  - The script is kept small and plain.
  - A browser test is later work (D20).

### The report on the engine

- **What stays:**
  - `reports/` mirroring `results/` (V208, V214);
  - sources and recipes (V207);
  - the tools section (V210);
  - drawing what a source hasn't drawn (V211);
  - rebuilding only what changed.
- **What changes:**
  - it is a document preset;
  - its sections come from the shared section presets;
  - its drawings join the command's job graph;
  - its look keys (`density`, `columns`, `font`, `size`, `accent`) move under `[report.layout]`, with `accent` becoming a token.
- **The default report, results first** (D22). Today it is Tools, then Leaderboard, then Pages, in `presets/default.toml`.
  0. Title page; contents.
  1. **Overview:** what was run (sources, sets, points, dates), as tiles.
  2. **Results:** each measured set's `summary.overview` and `summary.marginals`, included by id.
  3. **Pages:** each drawn set's pages, as a grid.
  4. **Compare:** compare figures, when the sources have any.
  5. **Tools:** what each tool was given.

  **Appendix:** the method record; your files.
- **Migration:** old keys are refused, naming the new (V282), and round 42's script (S-26) rewrites them.

### Steps (the round's outline)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| E-1 | `model.py` and `build.py`: the tree from presets; `--plan` | M | a preset and a recipe give the expected tree; a typo is refused naming the key | round 42 closed |
| E-2 | `prose.py`: the markup converter, Jinja2, terms, maths | S | each mark to TeX and HTML, escaping tested both ways | E-1 |
| E-3 | `html.py` and the shell; `heimdall.js` | M | the Python HTML tests above; today's summary's sort behaviour kept | E-1 |
| E-4 | `tex.py`, `heimdall.sty` for both engines, `project.py`; latexmk the one typesetter | M | the fixture compiles with latexmk under lualatex and pdflatex; a note survives a rebuild | E-1 |
| E-4b | Heimdall's own TeX Live: its recipe, its package list, doctor's checks (download asked first) | M | `heimdall doctor` names the TeX in use; the fixture summary's PDF the same bytes on two runs | E-4 |
| E-5 | The summary preset over one set; its blocks; its figures in the graph | M | the fixture set's summary: every section, the PDF's and the page's numbers equal | E-2, E-3, E-4, G-5, S-21 |
| E-6 | The report preset; `report_place`, `report_tex`, `report_html`, `viewer` retired | M | the report's tests; `drawn.key` and the incremental rebuild as before | E-5, G-6 |
| E-7 | The gallery on the shell | S | a set's `plots/index.html` as today's viewer shows it | E-3 |
| E-8 | The explorer page | M | its JSON embedded and parsed; the snippet equals what `[stats.sets]` would read | E-3, S-21 |

## Decided (2026-12-04)

- **D2** One workers key, `[plot] workers`, for every drawing (R41).
- **D4** Jinja2 joins the base's packages (with Q7's).
- **D6** The summary results first, the method last.
- **D9** `explorer.html` a page of its own.
- **D10** The engine replaces both pipelines; the report moves with it.
- **D11** lualatex by default, pdflatex an option.
- **D12** The engine widens `plot/figures/document.py`; `report_place`, `report_tex`, `report_html` and `viewer` move onto it.
- **D13** A Markdown subset inside Jinja2, terms and maths as macros.
- **D14** Sections as ask, answer, finding, reading, caveat; findings computed, each number linked to its method line.
- **D15** Each web page self-contained but for its figures.
- **D16** The explorer's data embedded in its page.
- **D17** Web figures SVG, PNG past `[web] svg_max_kb` (400 KB).
- **D18** Your notes in the work dir, `notes/<document>/<section>.tex`.
- **D19** The summary's TeX in the cache, the report's beside it; no zip.
- **D20** `heimdall.js` tested by Python tests of its HTML and by Node unit tests of its logic; a browser test later.
- **D21** One shell for every page: documents, a set's plot gallery, the explorer.
- **D22** The default report results first.
- **T1** Heimdall's own TeX Live, in this round; system TeX checked until then.
- **Dropped:** D7 and D8 (Overleaf).

## Assumptions that stand

1. The summary's PNG and SVG pages (V373) stay, made by poppler.
2. Maths on the web page stays as Unicode text (today's `webpage._math`), with no MathJax or KaTeX, so pages stay offline with no library.
3. The docs' `knowledge_site.html` is out of this plan.
4. The summary's cuts stay as they are today: 25 rows and 10 strata in the PDF.

**Out of scope:** the data-in-code plan's sweep of the rest of the framework; Overleaf; a browser test; any change to what a page of plots draws.
