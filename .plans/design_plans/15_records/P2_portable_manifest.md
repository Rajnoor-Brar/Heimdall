# P2 `points.json` names paths relative to its Run · M

Closes R1 and R12. Blocked by: none. Answers A and B of the gate shape it.

**Acceptance:**
- **The write:** `record.points_manifest` writes `products`, `results` and `output` relative to their Run's folder in their own tree: `results/<A>/<E>/<R>/` for products and results, `records/<A>/<E>/<R>/` for output. A library point's paths go through its `points/<p>` link. `config_file` is written portable (`paths.portable`), as `provenance.json` writes it. `record.FORMAT` becomes 3.
- **The readers:** `results.load`, `plot_data.members` and every other reader of those keys join a relative path to the Run folder the manifest was found in, and take an absolute one as it is (a format-2 record). One helper does this, `record.manifest_path(manifest, kind, text)`, so no reader joins by hand.
- **Old records:**
  - a format-2 `points.json` draws in place;
  - a test copies the fixture's Run to another records and results root and draws it, and each YODA read is under the copy;
  - an older Heimdall refuses a format-3 record, through `check_format`, unchanged.

**Files:** `record.py`, `results.py`, `plot_data.py`, the post tools that read `products` (found at the pickup by grep), `docs/live/records.md`; tests.

**Seams:** `tests/runner/test_results*.py` or the plot-data tests: a manifest with relative paths, one with absolute ones, and a copied Run.

**Not in it:** rewriting an old `points.json` (assumption 5); `provenance.json`, already portable.

**Check:** `python -m pytest -q -p no:cacheprovider tests/runner -k "manifest or results or plot_data or library"`, then `tests/runner -m 'not slow'`.
