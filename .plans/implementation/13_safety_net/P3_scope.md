# P3: tests see only their own (I-129, I-170, I-77)

Live doc: `docs/live/test-scope.md` (`affects: testing, live-runs`, `issues: I-129, I-170, I-77`). It holds the greeting's `registry` and the rule that a subprocess read is UTF-8. Its decision note is V445: a watch socket counts for the registry its greeting names.

## P3.1 A watch socket belongs to a registry (M)
- **Acceptance:**
  - The hub's greeting (`events.py`, where `uid`, `pid` and `config` are set) gains `registry: str(runs.folder())`.
  - `house_status.live_runs` keeps a greeting only when its `registry` equals `str(runs.folder())`. A greeting with no `registry` counts only when `runs.folder()` is the default registry (`<Himinbjorg>/runs`).
  - `events.VERSION` stays 1: the key is additive.
  - `test_detached_runs.py`'s whole-listing reads and `tests/runner/test_cluster.py:298`'s listing read the whole listing again, with no pid filter needed.
- **Files:** `framework/runner/events.py`, `house_status.py`; `tests/runner/test_live.py` or `test_runs.py`, `tests/integration/test_detached_runs.py`, `tests/runner/test_cluster.py`.
- **Check:** `python -m pytest -q tests/runner/test_runs.py tests/runner/test_live.py tests/runner/test_cluster.py`, then `-m slow tests/integration/test_detached_runs.py`.
- **Seam:**
  - a greeting from a fake hub, a real `Hub` with `HEIMDALL_RUNS` set elsewhere, is not in `live_runs()`, where before it was;
  - one with this registry is.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `69e5d3e`, `dca0dac`: the greeting's `registry`; `live_runs` compares it resolved. The seam test (two real hubs, one made with HEIMDALL_RUNS elsewhere) failed on the old code (`KeyError: 'registry'`). `test_detached_runs`' `--jobs` test reads the listing's first block as [1] now. Check: 231 passed; `-m slow test_detached_runs.py` 14 passed. No user run was live on the machine during the slow run, so the real case was the unit test's real hub only. The phase suite then found an import cycle (`events → runs → events`, the lazy import of `runs.folder`): the folder moved to `paths.runs_folder`, which `runs.folder` returns (`dca0dac`).

## P3.2 Every subprocess read is UTF-8 (S)
- **Acceptance:**
  - every `subprocess.run`, `Popen`, `check_output` and `check_call` in `framework/` that reads text (`text=True` or `universal_newlines=True`) passes `encoding="utf-8"`, and `errors="replace"` where the output is a tool's free text;
  - a test walks `framework/**/*.py` by `ast` and fails on any call with `text=True` and no `encoding`.
  - If the locale's cause (I-170) is found on the way, write it in the log; it is not this step's acceptance.
- **Files:** `framework/runner/tools_check.py`, `image.py`, `runs.py`, `record.py`, `cluster.py`, and any the AST walk finds; `tests/runner/test_encoding.py` (new).
- **Check:** `python -m pytest -q tests/runner/test_encoding.py`, which fails before the change.
- **Seam:** the AST walk.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `3bd77d5`: the AST walk found one, `runs.started_at`'s `ps` (`runs.py:248`); the plan's other five carry `encoding=` on their next line. The walk failed before the fix, passed after. I-170's locale cause not looked for.

## P3.3 The shell tests run on a conda root (S)
- **Acceptance:**
  - `NEEDS_VENV` (three copies: `test_shellrc.py:15`, `test_setup.py:189`, `:216`) becomes one `NEEDS_ENV` in `tests/conftest.py` or a shared helper. It is true when `$HEIMDALL_VENV/bin/activate` or `$HEIMDALL_MACHINE/base/activate.sh` exists, with the reason "no Python environment in Himinbjorg: build the stack".
  - Each of the 9 tests runs on this root and passes. A test that asserts a venv's own path is changed to assert the loaded environment's (base or venv), with the line's meaning kept.
  - `test_the_old_way_is_apt_and_a_venv` asserts no pixi command (`pixi install`, `pixi run`, `pixi.toml`), not the substring `pixi`, and runs on this root.
  - jsonschema's test is P6's.
- **Files:** `tests/conftest.py`, `tests/runner/test_shellrc.py`, `tests/runner/test_setup.py`, `tests/runner/test_stack_build.py`.
- **Check:** `python -m pytest -q -rs tests/runner/test_shellrc.py tests/runner/test_setup.py tests/runner/test_stack_build.py`. It shows only the zsh and ksh skips, where before it showed 11.
- **Seam:** the tests themselves.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `b26b0c1`: `support.needs_env()` (`python_env()`: base or venv); `a_machine` links the root's `base/` on a conda root, `a_base_machine` copies a `pyvenv.cfg` only where there is one. `test_gjallarhorn_loads_…` asserted the pinned `HEIMDALL_INSTALL`; the block names the shadow machine, whose `stack` it loads: it now asserts `<machine>/stack` (never run here before). The pixi test asserts no `pixi install`, `pixi run`, `pixi.toml`; `paths` import dropped. Check: 121 passed, only zsh and ksh skipped (was 11). Phase suite: 2954 passed, 3 skipped (jsonschema, zsh, ksh).
