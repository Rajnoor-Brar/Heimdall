# P2: an assignment apart from its folder (design P2, suggestion 6)

Live doc: `docs/live/assignment.md` (`affects: errand-file, paths, layout`, `issue: I-201`). It holds:
- `assignment`'s default;
- that the config's folder names only where the file is found;
- the decision note "the assignment names records, results, builds and the library; the folder names the file".

## P2.1 The default and the refusal gone (S)
- **Acceptance:**
  - `framework/schema/run.toml [errand.assignment]` is no longer `required`. Its doc says it defaults to the folder the file is in under `configs/`.
  - `config._errand_table`:
    - an `[errand]` with no `assignment`, for a file whose `path.parent.parent` is `configs_root()`, takes `path.parent.name`;
    - a file elsewhere with none is refused as now ("[errand] needs 'assignment'");
    - the "they must match" refusal is deleted.
  - Imported files keep their own assignment rule (`config_imports.py:331-334`, `_assignment_of`).
- **Files:** `framework/schema/run.toml`, `framework/runner/config.py`; `tests/runner/test_config.py`; the generated `reference/`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_config.py tests/runner/test_docs.py`.
- **Seam:** `config.load` on files under the test's `configs/` (conftest's `HEIMDALL_*` roots):
  - `configs/x/a.toml` with `assignment = "y"` loads, with `errand.assignment == "y"` and `run_dir` under `y/`;
  - `configs/x/b.toml` with none loads as `x`;
  - `./c.toml` with none is refused.
- **Blocked by:** none.
- **Log:**
- 2026-11-30, `526630a`: both tests failed on the old code ("they must match"). Check: 721 passed with P2.2's and `test_docs`. `make schema` regenerates `run.schema.json`, which `test_docs` compares.

## P2.2 What took the folder for the assignment (S)
- **Acceptance:**
  - Every `paths.resolve` call for a `BESIDE` key (`master`, `import`, `card`, `filters`, `style_file`) passes the naming file's `folder`. To find them: `grep -rn "resolve(" framework/runner | grep -v "folder="`. So the `ROOTS` fallback `configs_root() / assignment` is reached by no errand file.
  - A bare `card` in `configs/x/a.toml` with `assignment = "y"` resolves to `configs/x/`.
  - `executable` stays `build/<assignment>/`.
  - `house.config_names` and `ls_rows`: `heimdall ls <X>` lists `configs/<X>/`. A row whose errand's assignment differs from its folder shows it in a new `assignment` column, and in `LS_COLUMNS` for `--json`.
  - Two files in two folders whose configurations would write one Run folder are refused, as `config._shared_folders` refuses within imports. The clash test is extended across folders.
- **Files:** `framework/runner/paths.py` (docstring only, unless a caller is found), the callers found, `house.py`; `tests/runner/test_paths.py`, `test_house.py`, `test_config.py`.
- **Check:** `python -m pytest -q tests/runner/test_paths.py tests/runner/test_house.py tests/runner/test_config.py tests/runner/test_tool_path.py`.
- **Seam:** `config.load` and `house.ls_rows` over the test's `configs/`.
- **Blocked by:** P2.1.
- **Log:**
- 2026-11-30, `526630a`: no `BESIDE` resolve lacked `folder=` (`grep`), so only `paths.py`'s docstring changed. The cross-folder clash is `config._same_assignment`, run by the public `load` alone (an import's own load does not recurse). `ls` names a differing assignment on its line and in `--json`.

## P2.3 The live doc and the hints (XS)
- **Acceptance:**
  - `docs/live/assignment.md` holds P2.1–P2.2's facts and the decision note. Its "Stable pages need" names `errand-file.md`, `paths.md` and `layout.md`.
  - Hints and docstrings that say "configs/<A>/" for a config's place say "configs/<folder>/" where they mean the file: `grep -rn "configs/<A>" framework`.
  - Records keep `<A>/<E>/<R>`.
- **Files:** `docs/live/assignment.md`, the strings found.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py tests/runner/test_config.py`.
- **Blocked by:** P2.2.
- **Log:**
- 2026-11-30, `526630a`: `docs/live/assignment.md`, V448. The hints meaning the file's place say `configs/<folder>/`; those meaning the assignment (`build/<A>/`, records) are kept.
