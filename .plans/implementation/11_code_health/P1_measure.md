# P1: the measure

## P1.1 Every file over 800 lines, and its cuts · S
- **Acceptance:** `Implementation_Notes.md` lists each `.py` file of `framework/` over 800 lines. For each one, it gives:
  - its line count;
  - its jobs: the plan's job map for it, redrawn on the file as it stands, each row with its line range and names;
  - the cuts that [the cut rule](00_Plan.md#the-cut-rule) gives: each new module, its names, its rank, and the chain of imports among them;
  - or "One job: …", the sentence its docstring will open with;
  - or a `LEFT` entry, with the cut that rule 3 blocked.
- **Files:** `Implementation_Notes.md` only.
- **Check:** a throwaway script, `$HEIMDALL/forge/scratch/11/sizes.py`, reads the list's file names and prints each file of `framework/` over 800 lines that the list does not name. It prints nothing. The call graph of rule 1 is `$HEIMDALL/forge/scratch/11/calls.py`, and it is run for each file the list cuts.
- **Seam:** `sizes.py`, proven before it is trusted: with one file over 800 lines dropped from a copy of the list, it prints that file. Then, on the list itself, nothing.
- **Blocked by:** round 10's close.
- **Log:**
  - 2026-11-29: written in [the notes](Implementation_Notes.md#2026-11-29-p11-every-file-over-800-lines-and-its-cuts), 16 files at `65c84b8`. `sizes.py`'s seam: with a file dropped from a copy of the list it printed that file; on the list, nothing. `calls.py`, `layer.py` and `pulls.py` were run on each file cut. Three files are "One job:" (`stats/ranking.py`, `runner/plotdoc.py`, `plot/mpl/backend.py`); none is `LEFT`. `cli.py`'s cut needed one change beyond a move, the parser's handler binding (recorded there).

## P1.2 The rank check reads subpackages · S
- **Acceptance:** `tests/runner/test_imports.py`:
  - **a module's name** is its dotted path under `runner`, without `.py` and `__init__`: `report`, or `draw.report_tex` once a subpackage exists. One helper, `runner_modules()`, gives every module with its path, from `RUNNER.rglob("*.py")`. `__pycache__` is skipped;
  - **`runner_imports(path)`** returns dotted names:
    - it resolves a relative import by `node.level` against the importing module's package;
    - it keeps the longest prefix that is a module of `runner_modules()`;
    - `from . import x` names the module `x` of that package;
  - **the four tests** that glob `RUNNER.glob("*.py")` use `runner_modules()`: the rank test, the upward-import test, the cycle test and the tool-names test;
  - `RANKS` may hold dotted names. A subpackage's `__init__.py` is ranked as its package name.

  No subpackage exists yet, so every test's verdict at this commit is the one at the last.
- **Files:** `tests/runner/test_imports.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_imports.py`.
- **Seam:** a new test, `test_a_subpackage_module_needs_a_rank`, builds a scratch tree in `tmp_path` and calls the helpers on it, passing `RUNNER` as an argument. The tree has `runner/__init__.py`, `runner/a.py`, and `runner/zz/m.py` importing `from ..a import x`. Two checks:
  - `runner_modules` gives `a`, `zz` and `zz.m`;
  - `runner_imports` of `m.py` gives `{"a"}`.
- **Blocked by:** P1.1.
- **Log:**
  - 2026-11-29: `5ea967d`. `runner_modules(root)` and `runner_imports(path, root)` take the root as an argument, so the seam test calls them on its scratch tree. The four tests' verdicts at this commit were checked equal to the last's. `test_imports.py`: passed.
