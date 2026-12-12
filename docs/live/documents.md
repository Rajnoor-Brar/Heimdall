---
id: live-documents
summary: the documents engine (round 43): a document is one tree built from TOML presets and walked by a TeX and an HTML renderer; the summary is its preset
affects: plots-summary, plots-statistics, outputs, decisions-plots, settings-plot, docs-system
issue: none
code: framework/documents/__init__.py, framework/documents/model.py, framework/documents/build.py, framework/documents/prose.py, framework/schema/documents.toml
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
- **Prose** (`documents/prose.py`): templates `templates/<section>/<slot>.j2` (`ask`, `finding`, `reading`, `caveat`), Jinja2 strict (a missing field refused naming the template and the field), in a Markdown subset of our own (paragraphs, `- ` lists, `**bold**`, `*italic*`, `` `code` ``, links) read to TeX and to HTML, each output's specials escaped and anything else text. `num` formats a number as the summary does; `term("loss")` links its first use in a document to its definition (`terms.toml`); `math(tex, unicode)` is written twice (V377); `method(text, stage)` links a number to its line of the method record.

## No longer holds

- `[stats.summary]` holds `density` alone: it is a recipe.
- `latex.toml` holds the densities.

## Decisions

- **V597** A document is one tree built from TOML presets and walked by two renderers, TeX and HTML; the summary and (round 57) the report are presets of it. Gave up: two pipelines, each walking a structure of its own.

## Stable pages need

- plots-summary: the summary as a preset, its recipe in `[stats.summary]`.
- docs-system: `docs/reference/documents.md`, generated from `schema/documents.toml`.
