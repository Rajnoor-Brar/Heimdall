# Implementation Notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-30 · P1.4 · I-133 drops `bundle`.** "Bundle" now names a quantity's group of values (V452), so I-133's proposal to rename `plotmerge` to `bundle` is dropped; its close records this.
- **2026-11-30 · P1.1 · `--points q=` takes a value spec.** The round's P1 outcome names `--points`; `sweep.select_points` reads `q=<spec>` through `values.resolve` (a local import: `values` reads tags through `sweep`). An exact tag matches as before.
- **2026-11-30 · P1.3 · the round-trip test is in `test_values.py`.** `plotdoc._quantity` then `_quantity_of` over a real `Quantity`, beside the resolver it feeds.
- **2026-11-30 · P1.1 · `values.py` in the stable runner page's rank table.** `test_docs` holds that table equal to `RANKS`, so the module is named there in the same commit, as fe47f27 and 9f98c16 did for theirs. The page is at its 12000-byte cap: `values.py` joins the sweep row, and that row's `group_key`, `group_tag`, `group_labels` names go (the words stay). `tag_of` and `label_of` move to `values` (sweep imports them), since `values` importing `sweep` made a cycle.
