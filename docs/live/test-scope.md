---
id: live-test-scope
summary: a watch socket counts for the registry its greeting names, so a test's listing never shows a user's run; every subprocess read as text names UTF-8
affects: testing, live-runs
issue: I-129, I-170, I-77
---

# Tests see only their own (live)

## Now holds

- A hub's greeting holds `registry`: the registry its process writes (`paths.runs_folder()`, which `runs.folder()` returns). `house_status.live_runs` keeps a greeting only when its `registry` is this process's registry (compared resolved); a greeting with none, an older Heimdall's, counts only when this process's registry is the default, `<Himinbjorg>/runs`. `events.VERSION` stays 1: the key is additive.
- Every `subprocess.run`, `Popen`, `check_output`, `check_call` and `call` in `framework/` that reads text names `encoding="utf-8"` (`errors="replace"` where it reads a tool's free text); `tests/runner/test_encoding.py` walks the package by AST and refuses one that does not. `runs.started_at`'s `ps` was the last.
- The shell tests need a Python environment to load, a conda base's (`<machine>/base/activate.sh`) or a venv (`$HEIMDALL_VENV/bin/activate`): `support.needs_env()`, one mark for both, and their test machines link whichever the root has. On a conda root they run, and only the zsh and ksh ones skip where those shells are not installed.
- A test's registry is `forge/scratch/runs` (`tests/conftest.py`), so `heimdall runs`, `stop`, `watch` and every listing in a test see only the test's own runs, never the developer's live ones.

## No longer holds

- On Linux the sockets are abstract and every `@heimdall-watch-*` of the user was listed, whatever registry it wrote: a user's live run showed in a test's listing (I-129), and tests filtered by pid around it.
- Nine shell and stack-build tests skipped on a conda root: they asked for a venv's `bin/activate`, or asserted the word `pixi` absent from a script whose paths name the base.

## Decisions

- **V445** A watch socket counts for the registry its greeting names: abstract sockets have no folder to scope them, and the registry is what a test already scopes (`HEIMDALL_RUNS`).
- **Off the plan** (round 13's implementer, awaiting the developer's yes): the registry's folder is `paths.runs_folder()`, so `events` names it without importing `runs` (`test_imports` refuses the cycle); and `live_runs` compares registries resolved.

## Stable pages need

- `live-runs`: the greeting's `registry`, and `live_runs`' filter.
- `testing`: a test's listings see only its own registry.
