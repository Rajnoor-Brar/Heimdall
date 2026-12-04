# P2 · `[quantities.<q>] label`

Design: [R40](../../design_plans/20_stats/R40_legend.md) § Quantity labels; L5, L6, L7. Live doc: `docs/live/quantity-labels.md` (new; `affects: errand-file, plots-sets, plots-style`; V539, V540).

## Steps

**P2.1 The key and the model** (S). `[quantity.label]` in `schema/run.toml` after `[quantity.description]` (`:500`): `type = "str"`, doc "what a reader sees for the quantity: axes, legend lines, headings; LaTeX, as a point's label; its name when left out". `Quantity.label: str = ""` (`config_model.py`, after `description`); `config._quantity` reads `table.get("label", "")` and checks it with `no_tlatex` (`config.py:285`'s line); `_read_quantity` gives a compound's first field the label (`config_model.py:162`'s line takes `label` for `n == 0` only).
- Acceptance: an errand's label read; TLatex refused with its LaTeX as the hint; a compound's first field has it, the others none.
- Check: `python -m pytest -q tests/runner/test_quantity_labels.py -k model`.
- Files: `framework/schema/run.toml`, `framework/runner/config_model.py`, `framework/runner/config.py`, `tests/runner/test_quantity_labels.py` (new).
- Seam: `parse_at(raw(quantities=…), scratch / "t.toml")`.
- Blocked by: —. Log: 2026-12-04 done in `ef1df95`. Found: the Run's plot document (`plotdoc._quantity`, `QUANTITY_KEYS`) dropped every quantity field but points, silent and bundles, so the label rides there too, written only when set (Implementation_Notes).

**P2.2 The vocabulary and the one reader** (S). `label` in `schema/quantities.toml` for its words: `energies` `'$E$'`, `sqrts` `'$\sqrt{s}$'`, `beam_a` `'beam A'`, `beam_b` `'beam B'`, `beams` `'beams'`, and each other entry one fitting its `doc` (the implementer writes them; each in Implementation_Notes); its header comment lists `label`. `quantities.DECLARING` gains `"label"`. `values.quantity_label(quantity, *, axis=False) -> str`: `quantity.label`, else the vocabulary's `label` for `quantity.name` (or a derived axis's: P4.3), else `quantity.name`; with `axis=True`, `f"{label} [{unit}]"` when the vocabulary gives `unit` and the label does not already contain it. A `@run`/`@mark` pseudo-quantity (`plotdoc.py:1008`) returns its name.
- Acceptance: errand over vocabulary over slug; the unit on an axis only, not twice.
- Check: `python -m pytest -q tests/runner/test_quantity_labels.py -k vocabulary`.
- Files: `framework/schema/quantities.toml`, `framework/runner/quantities.py`, `framework/runner/values.py`, the test.
- Seam: `values.quantity_label` on `Quantity` objects (the real type).
- Blocked by: P2.1. Log: 2026-12-04 done in `ef1df95`, as `quantities.quantity_label`, not `values.` (an import cycle; Implementation_Notes). Labels written: Implementation_Notes.

**P2.3 No identity moves** (XS). A test: the same errand with and without `label` on a swept quantity gives each point the same `identity.identity_parts` and the same identity hash.
- Check: `python -m pytest -q tests/runner/test_quantity_labels.py -k identity`.
- Seam: `identity.identity_parts` over `sweep.points`' plans, as `tests/runner/test_sweeps.py:177` does for an override.
- Blocked by: P2.1. Log: 2026-12-04 done in `ef1df95`: four points, parts and hashes equal with labels on pdf and ptmin.

**P2.4 Live doc** (XS). `docs/live/quantity-labels.md`: Now holds the key, the vocabulary's labels, the reader rule; Decisions V539 (a quantity's label: LaTeX, shown wherever a reader sees the quantity, never where a user types it; in no identity), V540 (the vocabulary gives labels; an axis adds the unit).
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P2.3. Log: 2026-12-04 done in `ef1df95`; test_docs, test_config, test_errand_file, test_imports, test_key_spelling, test_selectors: 808 passed, 1 skipped.
