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
- **2026-11-15 · 1.1 done.** `config.PRESET = "heimdall:"`, `presets_root()`, `preset_path(name, where)`; `_import_path` resolves a `heimdall:` name first. `report_of` lets a preset's refusal through (not rewritten as "no report template") and takes a preset's `[report]` alone as the template, so the preset can hold its other tables (Functional: `template = "heimdall:default"`). `_assignment_of` needs no change: a preset is under no `configs/<A>/`, so it takes the importer's assignment; `_rebased` is called for it (another folder) and rewrites path keys alone, which a preset holds none of. `framework/presets/default.toml` holds its comment line. Tests in `tests/runner/test_layers.py` (the import tests live there; the plan's `test_config.py` does not exist): `test_a_heimdall_name_imports_one_of_heimdall_s_presets…` and `test_a_report_template_may_be_a_heimdall_preset`, each against a scratch presets folder (`presets_root` patched, so no test writes the checkout). On the old code: `HeimdallError: no file 'heimdall:default' to import`, and `has no attribute 'presets_root'`. Check: `-k heimdall` 2 passed; `test_layers.py` 26, `test_report.py`, `test_snapshot.py`, `test_v3.py` 90 passed; `test_docs.py` at the baseline two. `docs/live/presets.md` begun (V379).
