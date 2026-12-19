# Round 61 · P11 · `recipes/` reorganised

Design 05 § `recipes/` (G26 a). The one phase that changes code the old suite runs (F10).

### P11a · The move (M)

- **Acceptance:**
  - **The layout of 05 § `recipes/`, made by `git mv`, contents unchanged**, except the lines that name a moved path:
    - the Python into `engine/` and `installers/`;
    - the shared TOML into `config/`;
    - each `packages/<pkg>.toml` into `packages/<pkg>/recipe.toml`, beside that package's own folder where it has one.

    Every reference is updated in the same commit: `install.sh`, `gjallarhorn.sh`, `launch.sh`, the `Makefile`, `env/devtools.sh`, `env/overhaul.sh`, `framework/runner/` (`shellrc`, `setup`, `paths` and the rest of the 47 files `grep -rln "recipes/"` lists), `tests/runner/`, and `docs/`. A docs page naming a moved file gets its new path. A live doc `docs/live/recipes-layout.md` says what moved.
  - **Nothing is rebuilt:**
    - `python recipes/build_stack.py --list` before the move and `python recipes/engine/build_stack.py --list` after print the same, saved to `forge/scratch/v3/p11/` and diffed, with no package saying `changed`;
    - `python recipes/engine/verify.py` exits 0;
    - `./install.sh --help` runs.

    If any package says `changed`, the move is not committed and the step is `blocked`.
  - **No live file is written:** Himinbjorg's `machine.toml` and `recipes.toml` name recipe paths only in comments (F10), and stay as they are. `--list` and `verify.py` write nothing: the mtimes of Himinbjorg's top-level files and of `base/` are equal before and after.
- **Check:** the two `--list` outputs diffed; `python recipes/engine/verify.py`; `./install.sh --help`; then the old fast suite, `$LIGHT python -m pytest -q -m 'not slow'`, compared with P0a's baseline.
- **Files:** `recipes/`, `install.sh`, `gjallarhorn.sh`, `launch.sh`, `Makefile`, `env/*.sh`, the runner's and tests' files that name `recipes/`, `docs/`, `docs/live/recipes-layout.md`.
- **Seam:** `build_stack.py --list`; the old suite.
- **Blocked by:** P0a.
- **Log:** done 2026-12-19, 8ad17371: digests and `--list` equal before and after (`forge/scratch/v3/p11/`), with "no package says `changed`" replaced by digests equal, since 26 say it on main already (Notes, Issues); no `installers/` (Notes); `verify.py` and `./install.sh --help` exit 0; Himinbjorg's mtimes equal. The old fast suite after the move: 22 failed against the baseline's 19, the four new ones the move's (`test_install`'s fake repo, `test_recipes`' patched `HERE`), fixed in the commit (52 passed); `test_the_runs_together_by_their_marks` passed where the baseline failed it.

## The round's end

- **Acceptance:**
  - `main` merged into `overhaul` if it moved, each changed copy ported (`test_copies` green).
  - The old fast suite, then the old slow suite, then `$T3 tests3`, each alone, at the round's last commit, their counts in 00_Plan's Progress.
  - The round's one report.
- **Check:** `$LIGHT python -m pytest -q -m 'not slow'`; `$LIGHT python -m pytest -q -m slow`; `$T3 tests3`.
- **Blocked by:** every step done or `blocked`.
