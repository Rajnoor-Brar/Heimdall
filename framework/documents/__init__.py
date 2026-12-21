"""framework/documents — the documents engine (round 43, design 20's R43, V597): a document is one tree, built from TOML
presets and walked by two renderers, TeX and HTML.

* `model`: the tree (`Document` → `Part` → `Section` → blocks, the twelve block kinds) and the items a block's data is
  made of (`Table`, `Ranking`, `Text`, `Images`, their `Row`s and `Cell`s, a colour by its role, `Paint`).
* `build`: a preset with a recipe laid over it made a tree, checked before anything is read; `plan_lines`, `--plan`'s.
* `prose`: the Markdown subset to TeX and HTML, the Jinja2 environment, terms and maths.
* `html`, `tex`, `project`, `typeset`: the web page in the one shell; the TeX project, its manifest, latexmk.
* `blocks`: each block kind's `fill`, from what its caller gives it.

Of the same standing as `stats/`: it imports the standard library, `jinja2`, `numpy`, `stats` and `core.primitives.errors` (and
`core.primitives.fileio`) only; never `plot` or the rest of `runner` (tests/runner/test_imports.py). What it draws with (a look's
colours and text measures) its caller hands it.
"""

from pathlib import Path

#: The package's folder: its presets, sections, templates and web files.
ROOT = Path(__file__).resolve().parent
