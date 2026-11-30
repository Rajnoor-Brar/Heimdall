# P3: `points.json` names its paths relative to its Run; format 3 (design P2; R1, R12; gates A, B, J)

Live doc: `docs/live/records.md`. Now holds: the manifest's paths relative to the Run's folder in their tree; `roots` for post tools; `config_file` portable; format 3. No longer holds: absolute paths in `points.json`. Decision note V465 (A, B, J). Stable pages need: `provenance` (the format and the manifest's keys), `stages` or `run-flow` (`{points}`'s contract: wherever `grep -rln "{points}" docs/stable` finds it).

## P3.1 One way to read a manifest's path (S)
- **Acceptance:**
  - `record.manifest_path(run_folder: Path, text: str) -> Path` joins a relative path to the Run's folder, and returns an absolute one as it is (format 2).
  - `results.load` and `plot_data.recorded` call it, with the Run folder they found the manifest in. For `results` and `products` that is the results Run folder; for `output`, the records Run folder.
  - No other reader joins by hand: `grep -rn '\["products"\]\|"results"\|"output"' framework/runner` is read, and each reader of a manifest's path is listed in the log.
  - In this step the writer still writes absolute paths, so every existing test passes unchanged.
- **Files:** `framework/runner/record.py`, `results.py`, `plot_data.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_plot.py tests/runner/test_library.py tests/runner/test_serials.py`
- **Seam:** `record.manifest_path` on a relative path and on an absolute one; `plot_data.recorded` over a manifest with relative products.
- **Blocked by:** none.
- **Log:**
  - 2026-11-30, cdef609: the readers of a manifest's path: `results.load` (products, results, output) and `plot_data.recorded` (products), both through `record.manifest_path` now; `house_status`'s point view reads only `products`' names; `configure` (a dropped point's line), `stages.dropped_points` and `library.adopt` read names and identities; `overlay` reads the copy a ROOT file embeds, tags only. The seam's test was written with the code (on the old code the relative YODA stays relative). Check (+ the new file): 273 passed.

## P3.2 The writer: relative paths, `roots`, a portable `config_file`, format 3 (M)
- **Acceptance:**
  - `record.points_manifest` writes `products` and `results` relative to `plan.folders.results`, and `output` relative to `plan.folders.record`, through each point's `points/<name>`. A library point's paths therefore go through its link.
  - It writes `roots: {"records": str(folders.record), "results": str(folders.results)}`, which Heimdall never reads.
  - It writes `config_file` as `paths.portable(errand.path)`; `house_status`'s display of it goes through `paths.unportable`.
  - `record.FORMAT = 3`, with its comment saying why.
  - `post.py`'s docstring states `{points}`'s contract: paths relative to the Run's folders, joined to `roots` by a post tool.
  - `tests/integration/test_post.py`'s script joins with `roots`.
- **Files:** `framework/runner/record.py`, `house_status.py`, `post.py`; `tests/integration/test_post.py`; `docs/live/records.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_attempts.py tests/runner/test_plot.py tests/integration/test_post.py`
- **Seam:**
  - a new test, `tests/runner/test_manifest_paths.py`, that copies a fixture Run's `records/<A>/<E>/<R>` and `results/<A>/<E>/<R>` under another `HEIMDALL_RECORDS`/`HEIMDALL_RESULTS` root, the original kept. `plot_data.recorded` there gives every member's YODA under the copy;
  - a format-2 manifest with absolute paths, from before this step, read in place;
  - `check_format` on a format-4 manifest refuses.
- **Blocked by:** P3.1.
- **Log:**
  - 2026-11-30, f032a64: `test_why.py` held `FORMAT == 2`, moved to 3 with the code. `{points}` appears in `docs/stable/guide/paths.md` (not `stages` or `run-flow`), named in the live doc's Stable pages need. Check (+ `test_manifest_paths.py`, `test_why.py`, `test_house.py`): 285 passed.

## P3.3 Every writer of a manifest writes format 3 (XS)
- **Acceptance:**
  - `library.adopt`'s rewrite of a Run's `points.json` (`library.py:451-521`) writes the same relative form and format 3. It writes only through `record.points_manifest`'s helpers, or with the same keys.
  - `stages.py:289` and `configure.py:131` call `points_manifest`, unchanged.
- **Files:** `framework/runner/library.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_library.py tests/integration/test_library_share.py`
- **Seam:** `test_library.py`'s adopt test: the adopted Run's manifest is format 3, with relative paths that resolve to the library entry through the links.
- **Blocked by:** P3.2.
- **Log:**
  - 2026-11-30, 24c7924: the test failed first (format 2 kept). `record.relative_manifest` rewrites any format's entries relative, adds `roots` and a portable `config_file`. Check: 37 passed.
