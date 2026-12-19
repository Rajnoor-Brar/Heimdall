# Round 61 · P0 · The environment

The worktree, the packages, the new tree's empty skeleton, and the map of what is copied. Names (`PY3`, `LIGHT`, `T3`) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

### P0a · The worktree (S)

- **Acceptance:**
  - `~/Github/Heimdall-3` is a worktree on a new branch `overhaul`, made from `main`'s `HEAD` (`git worktree add ../Heimdall-3 -b overhaul main`). The main checkout's uncommitted files are not carried.
  - `source gjallarhorn.sh` in it sets `$HEIMDALL` to it (`gjallarhorn.sh:23`) and loads Himinbjorg's base and stack. It holds no `stack/` and no `env/venv/`.
  - No other pytest session runs on the machine (`pgrep -af pytest` is empty; RQ3: round 59's review ends first). If one is running, no suite starts until it ends.
  - The old fast suite passes there. Its count goes into Progress as the baseline, with P0a's commit (the branch's first, which is `main`'s head).
- **Check:** `git -C ~/Github/Heimdall worktree list`; then, in the worktree, `source gjallarhorn.sh && echo $HEIMDALL && pgrep -af pytest; $LIGHT python -m pytest -q -m 'not slow'`.
- **Files:** none.
- **Seam:** the old suite.
- **Blocked by:** none (the gate is answered); round 59's review done (RQ3).
- **Log:** done 2026-12-19: the old fast suite on main at 4107eb93: 19 failed, 5199 passed, 6 skipped (Issues); no pytest ran before it (round 59's review had ended).

### P0b · The overhaul's venv (S)

Written for RQ1 (a).

- **Acceptance:**
  - `recipes/overhaul.txt` pins each package at its newest release that has a CPython 3.12 manylinux x86_64 wheel: msgspec, pyzmq, apsw, fastavro, zstandard, uvloop, pyarrow, import-linter, pytest-asyncio, hypothesis and pytest-textual-snapshot. Before anything is fetched, `env/overhaul.sh --sizes` reads each wheel's size from `https://pypi.org/pypi/<name>/<version>/json` and prints the list and the sum. Above 150 MB the step stops (`blocked`, the list in Issues).
  - `env/overhaul.sh` makes `~/Himinbjorg/venv3` as `env/devtools.sh` makes the dev venv: the base's Python (`$HEIMDALL_VENV/bin/python -m venv --system-site-packages`), then `pip install --only-binary :all: -r recipes/overhaul.txt`. The live base's files are unchanged: `sha256sum` of `base/pixi.toml` and `base/pixi.lock` is equal before and after.
  - `env/overhaul_probe.py` prints each package's version and checks five facts:
    - `zmq.has("curve")`;
    - `apsw.sqlite_lib_version()` is at least 3.45;
    - fastavro accepts `codec_compression_level` with `codec="zstandard"`, and a level-19 file of the same 10,000 records is smaller than a level-1 file;
    - pyarrow writes and reads back a zstd level-19 Parquet file;
    - `import uvloop` works.

    Each fact goes into [Implementation_Notes](Implementation_Notes.md). If CURVE is missing, that is an Issue blocking round 63, not this round. If fastavro has no level setting, design 03's fallback applies, noted.
- **Check:** `bash env/overhaul.sh --sizes && bash env/overhaul.sh && $PY3 env/overhaul_probe.py`.
- **Files:** `recipes/overhaul.txt`, `env/overhaul.sh`, `env/overhaul_probe.py`, `docs/live/overhaul.md` (new: the branch, `venv3`, how to make it, how the new tests run).
- **Seam:** the probe.
- **Blocked by:** P0a.
- **Log:** done 2026-12-19, 9f228ae1: venv3 made, the probe's five facts hold (Notes); `backports.zstd` added; `pytest-textual-snapshot` postponed.

### P0c · The new tree's skeleton (S)

- **Acceptance:**
  - `framework3/` holds design 05's packages, each with an empty `__init__.py`: `core/{primitives,logging,errand,tools,execution,offices,watcher,ui,cli}`, `painter`, `plots`, `documents`, `stats`, `reports`, `utilities`, and the data folders `schemas/`, `standard/`. The `bin/` scripts come in round 64.
  - `pyproject.toml`'s `[tool.importlinter]` names the root packages and one layers contract, top to bottom. Each line lists siblings that may not import each other:
    - `core.cli`
    - `core.ui`
    - `core.watcher`
    - `plots | reports | documents | utilities`
    - `core.execution`
    - `core.offices | painter | stats`
    - `core.tools`
    - `core.errand`
    - `core.logging`
    - `core.primitives`

    A second contract: `painter` and `stats` import nothing of `core` but `core.primitives`. 05's rank table is corrected to match (00_Plan F1). Rounds 63 and 64 may move a package between layers when they fill it; each move is a note.
  - `tests3/conftest.py`:
    - puts `framework3/` first on `sys.path` and removes every entry ending in `/framework` (F5);
    - makes the roots as `tests/conftest.py` does, into `forge/scratch/v3/`: the fixture work synced from `tests/fixtures/work`, a shadow Himinbjorg whose `stack/`, `base/`, `apps/` and `forge/downloads/` are links to the real root's, and every `HEIMDALL_*` root variable;
    - keeps `tests/fixtures` and `tests/reference` byte for byte (the same session guard).

    `tests3/test_isolation.py` proves `import runner` raises and every root is under `forge/scratch/v3/`.
- **Check:** `PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports && $T3 tests3`.
- **Files:** `framework3/**/__init__.py`, `pyproject.toml`, `tests3/conftest.py`, `tests3/test_isolation.py`.
- **Seam:** `tests3`'s session.
- **Blocked by:** P0b.
- **Log:** done 2026-12-19, b82f8b03: tests3 green, lint-imports 3 contracts kept, test_isolation green.

### P0d · The copy map (S)

- **Acceptance:**
  - `framework3/COPIED.toml` holds one `[[copy]]` a copied file: `from` (its path under `framework/` or `tests/`), `to`, and `blob` (`git rev-parse HEAD:<from>` when it was copied).
  - `tests3/test_copies.py` fails, naming each file to port, when a `from` file's current blob differs from its `blob`. It also fails when a `to` is missing.
  - Empty at first: the test passes with no entries.
- **Check:** `$T3 tests3/test_copies.py`.
- **Files:** `framework3/COPIED.toml`, `tests3/test_copies.py`.
- **Seam:** the test.
- **Blocked by:** P0c.
- **Log:** done 2026-12-19, 81e38b38: test_copies green.
