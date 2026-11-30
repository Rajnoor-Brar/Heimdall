# P1: one value resolver, and bundles (design P4, suggestion 4)

Live doc: `docs/live/bundles.md` (`affects: plots-sets, sweeps, errand-file`, `issue: I-201`). It holds the value spec, bundles and their order, the bare quantity name, and the decision notes "one resolver for every choice of values" and "a bundle includes bundles, `all` among them".

## P1.1 `values.resolve` (M)
- **Acceptance:**
  - `framework/runner/values.py` (rank 1, in `RANKS` and `PLUGINS_MAY_IMPORT`) has `resolve(quantity, spec, where) -> list[int]`. A spec is:
    - `"all"`;
    - a bundle's name;
    - a tag;
    - a glob;
    - `"!tag"` (or `"!glob"`);
    - a number (a value equal to it);
    - `"#N"`;
    - a list of those.

    Indices come in the order written, each once. Only exclusions give every other value. A spec naming no value is refused with the tags and `did_you_mean`.
  - `one(quantity, spec, where) -> int` is `resolve` with exactly one index. `quantities.select` becomes it; its tag → exact value → `#N` order is kept for a scalar spec.
  - `sweep_sets.resolve` keeps its signature: its quantity check, then `values.resolve`.
- **Files:** `framework/runner/values.py`, `__init__.py`, `quantities.py`, `sweep_sets.py`; `tests/runner/test_values.py` (new).
- **Check:** `python -m pytest -q tests/runner/test_values.py tests/runner/test_sweeps.py tests/runner/test_imports.py $(grep -ln "sweep_sets\|select(" tests/runner | head -20)`.
- **Seam:** `values.resolve` over a real `config_model.Quantity`. Every existing set and `--points` test passes unchanged, which shows the behaviour is kept.
- **Blocked by:** none.
- **Log:**

## P1.2 Bundles read and checked (M)
- **Acceptance:**
  - The schema has `[quantity.bundles]`: a table of a bundle's name to a list of specs, or `{ tags = [...], include = [...] }`.
  - `Quantity` gains `bundles: dict[str, list[int]]`, resolved at load:
    - includes in the order named (`"all"` allowed), then tags, each value once, `!` removing;
    - refused, each naming the bundle and the quantity: an include naming no bundle of the quantity; a cycle, named (`a → b → a`); a bundle named `all` or like a tag; an empty result.
  - `values.resolve` reads a bundle's name as its indices.
- **Files:** `framework/schema/run.toml`, `framework/runner/config.py` (`_read_quantity`), `config_model.py`, `values.py`; `tests/runner/test_values.py`, `test_config.py`; the generated `reference/`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_values.py tests/runner/test_config.py tests/runner/test_docs.py`.
- **Seam:** `config.load` of a file holding the design plan's example (`lo`, `qed`, `nnpdf`, `no_mc`), and one file per refusal.
- **Blocked by:** P1.1.
- **Log:**

## P1.3 Bundles in the plot document (S)
- **Acceptance:**
  - `plotdoc._quantity` writes a quantity's bundles, resolved, as tags lists: `bundles = { lo = [...] }` under `[quantities.<q>]`.
  - `_quantity_of` reads them back, so a document's sets resolve `pdf = "lo"` with no errand file.
  - A document without `bundles` reads as now.
- **Files:** `framework/runner/plotdoc.py`; `tests/runner/test_plot*.py` (the one holding `plotdoc` round trips: `grep -ln "_quantity_of\|plotdoc.load" tests/runner`).
- **Check:** `python -m pytest -q $(grep -ln "plotdoc" tests/runner)`.
- **Seam:** `plotdoc.write` then `plotdoc.load` over members built as `plot_data.recorded` builds them.
- **Blocked by:** P1.2.
- **Log:**

## P1.4 The live doc, and I-133's word (XS)
- **Acceptance:**
  - `docs/live/bundles.md` is complete. Its "Stable pages need" names `plots-sets.md`'s filter bullet and `sweeps.md`.
  - `Implementation_Notes.md` records that I-133 drops `bundle` (its line is the close's).
- **Files:** `docs/live/bundles.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P1.3.
- **Log:**
