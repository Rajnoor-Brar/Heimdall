---
id: documents-keys
summary: every key of a document preset, a section preset, a block, a recipe and [layout]
code: framework/schemas/documents.toml, framework/documents/build.py
generated: true
---

# Documents' keys

Generated from `framework/schemas/documents.toml`; change it there. A summary's recipe is an errand's `[stats.summary]`; the presets and sections are under `framework/documents/`.

## A document preset

| Key | Type | Default | Choices | What it is |
|---|---|---|---|---|
| `id` | str | required |  | the document's name: its file's stem, and the first part of an include (`summary.marginals`) |
| `title` | str |  |  | its title, on its title page and over its web page |
| `front` | list of str |  |  | the blocks before its first part, by kind: `title`, `contents` |
| `part` | list of table |  |  | its parts in order, each `{ id, title, sections = [<section id>, …] }` |
| `appendix` | list of table |  |  | its appendices, after its parts, as its parts; lettered A, B, … |
| `layout` | table |  |  | its [layout] keys over the defaults below |

## A part (`[[part]]`, `[[appendix]]`)

| Key | Type | Default | Choices | What it is |
|---|---|---|---|---|
| `id` | str | required |  | the part's id, unique in its document |
| `title` | str |  |  | its title |
| `sections` | list of str | required |  | its sections, by id: each a file framework/documents/sections/<id>.toml |

## A section preset

| Key | Type | Default | Choices | What it is |
|---|---|---|---|---|
| `id` | str | required |  | the section's id, its file's stem and its anchor on the web page |
| `title` | str | required |  | its title |
| `ask` | str |  |  | the template of the question it answers, `<section>.<slot>` (templates/<section>/<slot>.j2), under its title |
| `note` | str |  |  | a line under its title, as written (a report's section's `note`, round 57) |
| `only` | str |  | `html`, `pdf` | where it shows: both (""), the web page alone, the PDF alone |
| `when` | str |  |  | a condition on the set it shows for: a name of build.WHEN (`baseline`), `not` one, or one compared with a number (`varied >= 2`) |
| `block` | list of table |  |  | its blocks in order, each a [[block]] table |

## A block (`[[block]]`)

| Key | Type | Default | Choices | What it is |
|---|---|---|---|---|
| `kind` | str | required | `title`, `contents`, `prose`, `tiles`, `view`, `table`, `record`, `pages`, `compare`, `tools`, `files`, `raw` | what it shows (docs/stable/internals/documents.md § A document is a tree); pages, compare and tools are round 57's |
| `id` | str |  |  | its id, unique in its document (default: `<section>.<n>`, n its place) |
| `only` | str |  | `html`, `pdf` | where it shows, as a section's; a raw block names one |
| `when` | str |  |  | a condition, as a section's |
| `template` | str |  |  | a prose block's template, `<section>.<slot>` |
| `view` | str |  |  | a view block's view, by id (docs/reference/views.md) |
| `cut` | int |  |  | a view block's pages in the PDF, the first so many (0: all); the web page holds every one, and says so |
| `table` | str |  |  | a table block's table, by id |
| `files` | list of str |  |  | a files block's files, paths under the work dir |
| `caption` | str |  |  | a files block's caption |
| `text` | str |  |  | a raw block's LaTeX or HTML, as written |
| `title` | str |  |  | a title block's title (default: its document's) |
| `subtitle` | str |  |  | a title block's subtitle (default: the set's heading) |
| `kicker` | str |  |  | a title block's kicker, the small line over the title |
| `depth` | int |  |  | a contents block's depth (0: the layout's contents_depth) |
| `set` | str |  |  | a pages block's plot set (round 57) |
| `figure` | str |  |  | a compare block's figure (round 57) |

## A recipe (`[stats.summary]`)

| Key | Type | Default | Choices | What it is |
|---|---|---|---|---|
| `density` | str |  | `compact`, `dense`, `normal`, `roomy`, `spacious` | how tightly it is set (the layout's density; kept here as [stats.summary] density has always been) |
| `drop` | list of str |  |  | sections left out, by id |
| `add` | list of table |  |  | sections added, each `{ section = "<id>", part = "<part>", after = "<section>" }` (after: default the part's end) |
| `include` | list of table |  |  | another document's sections, each `{ section = "<document>.<section>", part, after }` |
| `order` | list of str |  |  | the parts in this order, by id; those not named after them, in the preset's order |
| `layout` | table |  |  | [layout] keys over the preset's |
| `web` | table |  |  | [web] keys: the web page's own |

## `[layout]`

| Key | Type | Default | Choices | What it is |
|---|---|---|---|---|
| `paper` | str | `"a4"` | `a4`, `letter` | the paper |
| `orientation` | str | `"portrait"` | `portrait`, `landscape` | the paper's orientation |
| `margins` | list of float | `[18.0, 18.0, 22.0, 20.0]` |  | the margins in mm: left, right, top, bottom |
| `columns` | int | `1` |  | the prose's columns: 1, or 2 (multicol); tables and figures always across the page |
| `density` | str | `"normal"` | `compact`, `dense`, `normal`, `roomy`, `spacious` | how tightly it is set: the body's size, a table's text, the lines and the gaps ([density.<level>] below) |
| `font` | str | `"sans"` | `sans`, `serif` | the body's family |
| `size` | float |  |  | the body's size in pt (default: the density's) |
| `header` | list of str | `["title", "section"]` | `title`, `section`, `page`, `date`, `version` | the running head's fields, left to right |
| `footer` | list of str | `["page"]` | `title`, `section`, `page`, `date`, `version` | the foot's fields (page: page N of M) |
| `title_page` | bool | `true` |  | a title page of its own; off, the title heads the first page |
| `parts` | bool | `true` |  | a part's title before its sections, each part on a new page |
| `numbering` | str | `"part.section"` | `part.section`, `section`, `none` | how parts and sections are numbered: a part 1 and its sections 1.1; sections 1, 2, … across parts; none |
| `contents_depth` | int | `2` |  | the contents' depth: 1 parts, 2 their sections too; 0 no contents |
| `figures_list` | bool | `false` |  | a list of figures after the contents |
| `tables_list` | bool | `false` |  | a list of tables after the contents |
| `grid` | table | `{}` |  | a figure grid's columns per section, `{ <section id> = n }` (default 1: a figure the text's width) |
| `floats` | str | `"here"` | `here` | the float policy: here, where it is placed, never floating |
| `engine` | str | `"lualatex"` | `lualatex`, `pdflatex` | the TeX engine latexmk runs (D11): lualatex with OpenType fonts, or pdflatex |

## `[web]`

| Key | Type | Default | Choices | What it is |
|---|---|---|---|---|
| `svg_max_kb` | int | `400` |  | a figure on the web page is its SVG up to this many KB, past it its PNG (D17): a scatter of thousands of points |
| `explorer_max_kb` | int | `2000` |  | a stat set's explorer embeds its costs up to this many KB (round 57 P7.1); past it, it opens as recorded, saying why |

## Densities

| Level | body | table | stretch | parskip | display | columns |
|---|---|---|---|---|---|---|
| `compact` | 8 | 7 | 1.25 | 0 | 3 | 3 |
| `dense` | 9 | 7.5 | 1.35 | 0 | 4.5 | 3 |
| `normal` | 9.5 | 8 | 1.42 | 0 | 6 | 2 |
| `roomy` | 10.5 | 8 | 1.5 | 0 | 8 | 2 |
| `spacious` | 11.5 | 8.5 | 1.55 | 2 | 10 | 2 |
