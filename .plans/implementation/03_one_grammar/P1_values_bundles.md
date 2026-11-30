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
- 2026-11-30: `values.py` (rank 1): `resolve`, `one`, and `tag_of`/`label_of` moved from `sweep` (which imports them; `values` importing `sweep` was a cycle, test_imports). `quantities.select` is `values.one`; `sweep_sets.resolve` keeps its quantity check, then `values.resolve`; `--points q=<spec>` reads it too (Implementation_Notes). The stable runner page's rank table names `values.py` (test_docs holds it to `RANKS`; Implementation_Notes). Check: test_values, test_sweeps, test_imports, test_selectors, test_cluster and the other set and select tests: in 1142 passed. ruff, mypy clean.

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
- 2026-11-30: `[quantity.bundles]` in the schema; `values.read_bundles` from `config._quantity`, a compound's fields sharing them. Seam: the design plan's `lo`, `qed`, `nnpdf`, `no_mc` load to `[0,1,2]`, `[3,4]`, `[0,1,3,4]`, `[0,1,2,3,4]`; one file per refusal (all, a tag's name, an unknown include, a cycle `a → b → a`, a spec naming no value, an empty list, an empty result). Check: `heimdall build --framework docs` 0; test_values, test_config, test_docs pass.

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
- 2026-11-30: `plotdoc._quantity` writes bundles as tags lists, `_quantity_of` reads them back (`QUANTITY_KEYS` gains `bundles`); a document without them reads as before. Check: the round trip in test_values, and every plotdoc test of the set above, pass.

## P1.4 The live doc, and I-133's word (XS)
- **Acceptance:**
  - `docs/live/bundles.md` is complete. Its "Stable pages need" names `plots-sets.md`'s filter bullet and `sweeps.md`.
  - `Implementation_Notes.md` records that I-133 drops `bundle` (its line is the close's).
- **Files:** `docs/live/bundles.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P1.3.
- **Log:**
- 2026-11-30: `docs/live/bundles.md`, V451 and V452; Stable pages need names plots-sets' filter bullet, sweeps and errand-file. Implementation_Notes records I-133's `bundle` dropped. Check: build 0, test_docs passes.
