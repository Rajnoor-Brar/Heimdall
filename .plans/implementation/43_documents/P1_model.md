# P1 · The model and the build (E-1)

Design: [R43](../../design_plans/20_stats/R43_documents.md) § One model, two renderers; § Layout from TOML; § A section preset; § Building a document, steps 1 and 6. Live doc: `docs/live/documents.md` (new).

**P1.1 The package and its rule** (S; D1).
- `framework/documents/__init__.py`, and a test in `tests/runner/test_imports.py` beside the stats one: `documents` imports the standard library, `jinja2`, `numpy` and `stats` only.
- Check: `python -m pytest -q tests/runner/test_imports.py`.
- Blocked by: P0.

**P1.2 The tree** (M; D12).
- `documents/model.py`: `Document` → `Part` → `Section` → blocks. The twelve block kinds of R43's table (`title`, `contents`, `prose`, `tiles`, `view`, `table`, `record`, `pages`, `compare`, `tools`, `files`, `raw`), each a frozen dataclass with its `only` ("", "html", "pdf") and its id.
- `Cell`, `Row`, `Table`, `Ranking` move from `plot/figures/document.py`, verbatim; `document.py` re-exports them until P5.6 removes it.
- `pages`, `compare` and `tools` exist in the model, their `fill` in round 57; this round's build refuses them in a summary preset naming round 57.
- Each section's anchor is its id (R43 § The contents). Numbering, parts and contents depth come from `[layout]`.
- Check: `python -m pytest -q tests/runner/test_documents_model.py` (new).
- Blocked by: P1.1.

**P1.3 Presets, sections and `[layout]`** (M).
- `documents/presets/summary.toml`, `documents/sections/<id>.toml` for the summary's sections (P5.2 fills them; here the fixtures), `documents/terms.toml` (P2's).
- `framework/schema/documents.toml`: every key of a document preset, a section preset and `[layout]` (R43's list: paper, orientation, margins, columns, density, fonts, header and footer fields, title page, parts, numbering, contents depth, lists of figures and tables, the grid's columns per section kind, the float policy, the engine). Density's five levels move here from `schema/latex.toml`, read by both until round 57.
- `documents/build.py`: a preset with a recipe laid over it (adds, drops, reorders, `include = "<document>.<section>"`, `[layout]` keys), `when` on a section or block, checked before anything is read. An unknown key or id is refused naming the known ones (`did_you_mean`).
- **Where a summary's recipe lives:** `[stats.summary]` in an errand (or `[stats.sets.<s>] summary`), its keys those of a recipe. The keys that today shape the summary (`[stats] detail`, `best_n`, its formats; read at pickup) stay where they are and are read into the tree.
- `--plan` prints the tree: parts, sections, blocks, each block's inputs, and the figures it places.
- Acceptance: a preset and a recipe give the expected tree; an include brings the section; a typo is refused naming the key; `--plan` prints the fixture's tree.
- Check: `python -m pytest -q tests/runner/test_documents_build.py` (new), `tests/runner/test_key_spelling.py`.
- Files: `framework/documents/`, `framework/schema/documents.toml` + generated references, tests.
- Blocked by: P1.2.

**P1.4 Live doc** (XS). `docs/live/documents.md`: the tree, the blocks, presets and recipes, `[layout]`. **V597:** a document is one tree built from TOML presets and walked by two renderers; the summary and (round 57) the report are presets of it.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P1.3.
