# Round 61 · P1 · Primitives

The recorder of today's plans, and the eleven modules of rank 0 (00_Plan F1).

### P1a · The plan recorder (S)

The identity golden exists (`tests/golden/identity_parts.json`, written by `tests/runner/test_identity_golden.py`'s `write`), and is reused as it is (F7). This step records what it lacks.

- **Acceptance:**
  - `tests3/golden/record.py` is a script run with the base's Python on the worktree's old `framework/`, with `runner` imported as `tests/conftest.py` imports it. It sets the `HEIMDALL_*` roots as that conftest does, into `forge/scratch/v3/golden/`: the fixture work synced there and its `make all` run under `$LIGHT`.
  - For every errand of the fixture work (`configs/<A>/<E>.toml`) and every configuration in it, it plans as `heimdall run --plan` does (`session_plan.build_plans`), and writes `tests3/fixtures/plans.json` (sorted keys). Each configuration gets either:
    - its points, and for each point its identity, seed, and each step's argv as an identity writes paths (`paths.identity_texts`), binaries masked as the identity golden masks them; its units, shards with their quorum, merges and the stages it runs;
    - or its refusal's message.
  - The file records the old code's commit. Run twice, it is byte-equal (`--check` runs it twice and compares).
- **Check:** `$LIGHT python tests3/golden/record.py --check` (the base's Python, stack loaded).
- **Files:** `tests3/golden/record.py`, `tests3/fixtures/plans.json`.
- **Seam:** the recorder's own `--check`.
- **Blocked by:** P0d.
- **Log:** done 2026-12-19, 1723618e: 46 configurations recorded, no plot refusal among them.

### P1b · The plain primitives (M)

- **Acceptance:**
  - Copied into `framework3/core/primitives/` (each in `COPIED.toml`): errors, fileio, formats, labels, values, paths, hepfiles, plugins, colormaps, palettes, image. The data they read move to `framework3/schemas/style/`: `colormaps*.toml` and `palettes.toml`, today under `framework/plot/` (each copy's path to it changed to the new place, nothing else).
  - `paths.heimdall_root()` still returns the checkout's root. Its copy finds it from its own `__file__` one level deeper (`framework3/core/primitives/` against `framework/runner/`). `{heimdall}` in a portable path must mean the same folder as before. A test plants a path under the root and expects `{heimdall}/…`.
  - Their tests are copied from `tests/runner/` (`test_errors*`, `test_fileio*`, `test_formats*`, `test_values*`, `test_paths*`, `test_colormaps*`, `test_palettes*`, `test_image*`, and the parts of others that test only these modules) into `tests3/core/primitives/`, imports rewritten. Every copied test passes.
- **Check:** `$T3 tests3/core/primitives && PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports && $T3 tests3/test_copies.py`.
- **Files:** `framework3/core/primitives/`, `framework3/schemas/style/`, `tests3/core/primitives/`, `framework3/COPIED.toml`.
- **Seam:** the copied tests.
- **Blocked by:** P0d.
- **Log:** done 2026-12-19, 5633c4b7: tests3 and lint-imports green; old tree untouched.

**Phase end:** `$T3 tests3` whole; `lint-imports`; `git diff --stat <P0a> -- framework tests` empty.
