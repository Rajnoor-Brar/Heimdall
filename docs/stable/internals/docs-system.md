---
id: docs-system
summary: how the docs are generated and checked; the page model, the map, the drift report, the site
code: framework/utilities/knowledge/knowledge.py, framework/core/cli/docs.py, framework/utilities/knowledge/knowledge_site.html
---

# The docs system

- `knowledge.py` (low rank, so the CLI can use it) reads pages and frontmatter, and builds the map, the drift report and the site. It holds no text of its own.
- `docs.py` (top rank, as it reads the CLI's parser) renders generated pages and writes them: `heimdall utils build --framework docs`.
- `tests/runner/test_docs.py` holds the pages to [writing](../../rules/writing.md), and the generated pages to their sources.

| Output | From | Where | Committed |
|---|---|---|---|
| The map | every page's frontmatter | `docs/MAP.md` | yes, and a test fails when it is stale |
| Settings reference | the schema, `base.toml`, `framework/stats/style.toml` (the stats look, which `explain` does not answer), `settings.toml`, `tool.toml`. Keys nest under their tables by heading level; each has a Type / Default / Acceptable table, then its special keywords as a list, then its prose | `docs/reference/settings/` | yes, likewise |
| Commands, key index | the CLI's parser, its commands in the help's order, a group's under its full spelling; every setting, one line each | `docs/reference/` | yes, likewise |
| The settings files | `heimdall.toml`'s and `machine.toml`'s keys, from the constants that read them (`docs._file_keys`); a test holds every key the code reads to a row | `docs/reference/files.md` | yes, likewise |
| Colour maps, views | the colour maps' files, by source; `schema/views.toml`, each view's question, tables and when it is drawn | `docs/reference/colormaps.md`, `views.md` | yes, likewise |
| Documents' keys | `schema/documents.toml`: a document preset's, a section's, a block's, a recipe's and `[layout]`'s keys | `docs/reference/documents.md` | yes, likewise |
| The work-dir agent's context | `stable/start/model.md`, `everyday.md`'s "What to write", the first errand file of `guide/errand-file.md`, the commands; at most 16 KB | `docs/client/CONTEXT.md`, printed by `heimdall utils context` | yes, likewise |
| The browser | every page but `live/`'s, one string a line so its diff is the page's (`docs.browser_pages`) | `docs/html/pages.js`, read by `docs/docs.html` with `html/app.js` and `html/style.css` (authored) | yes, likewise |
| The site | the same, as one self-contained page | the forge's `docs/index.html`, by `heimdall docs` | no: Heimdall holds nothing built |

**Drift** is `git diff --name-only <CRYSTAL.toml's commit>` against each stable page's `code:`, leaving out pages a live doc names. It finds what prose alone never could: code that moved under a page.

**Why generated markdown is committed:** agents and GitHub read it with no stack loaded. **Why the site is not:** it would churn on every change, and nothing reads it but a browser on this machine.
