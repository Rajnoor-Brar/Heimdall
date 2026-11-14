# Phase 1 · The resolver and `presets`

Verified when: `heimdall:default` resolves as an import and as a report template; `presets` is imported first, absent meaning the default; `--show-config` names the preset as a source.

### Step 1.1 · `heimdall:` names (S)
- **Acceptance:** R1. `[file] import = ["heimdall:default"]` reads `framework/presets/default.toml` (empty at this step); an unknown preset is refused, listing those there; `_assignment_of` and `_rebased` need no change for it, or the change is made and the log says why. `docs/live/presets.md` begun.
- **Files:** `framework/runner/config.py` (`_import_path` `:731`, `_assignment_of` `:808`, `_rebased` `:817`), `framework/runner/report.py` (`template`), `framework/presets/default.toml` (empty), `docs/live/presets.md`; `tests/runner/test_config.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py -k heimdall`
- **Blocked by:** 0.1.

### Step 1.2 · `[file] presets`, imported first (S)
- **Acceptance:** R2, R4. Absent means `["heimdall:default"]`; `false` none; a list others; `drop` works on what a preset gave; a preset holding `[errand]` is refused. `--show-config` names `heimdall:default` as the source of the tables it gave (Found while planning). The identity golden test passes; `heimdall run <a fixture Run> --why` says nothing changed.
- **Files:** `config.py` (`_imports` `:842`), `framework/runner/cli.py` (`show_config` `:1458`), `framework/schema/run.toml` (`[config.presets]`), `framework/schema/v3.toml` (`presets`), `docs/reference/`; `tests/runner/test_config.py`, `test_why.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py tests/runner/test_why.py tests/runner/test_identity_golden.py tests/runner/test_docs.py`
- **Blocked by:** 1.1.

## Log
