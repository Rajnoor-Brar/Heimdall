# Round 67 · P2 · `hpc`, then `param`

L4 a, L5 a, L7 a, round 66's Q3 a. Each over `ssh`, each step on your word. What each holds is 00's F6 and F7, read 2026-12-22 and read again first.

### ⏸ P2a · `hpc` pulled and installed (M)

- **Acceptance:**
  - `squeue` shows none of your jobs, and `heimdall runs` there nothing live: a pull under a running job changes the code it runs.
  - The checkout's untracked items (`.plans/implementation/38_…` and `39_…`, two `landscape.py`, `test_landscape.py`, `test_shards.py`) moved to `~/Himinbjorg/forge/hpc-untracked-<date>/`, listed, each compared with git's history (five of them are there word for word, read 2026-12-22). Anything else untracked or changed: stop.
  - `main` pulled, fast-forward only.
  - **The base:** `pixi.toml` and `pixi.lock` backed up as `*.bak-<date>`; a dry solve on a copy of the two first, then `build_stack.py --base`. It may only add: the 18 wheels `[base] pypi` brings, about 80 MB from PyPI (msgspec, pyzmq, apsw, fastavro, zstandard, uvloop, pyarrow, textual and the tests' three, with what they need). A package of the base that would move: stop. That is likely, as `hpc`'s base is older than this PC's and I-233 lists two packages it may lack; then `hpc` keeps its base and runs on a venv by `env/overhaul.sh`, as it does for the drills, and `$PY3` names it in its shell block.
  - App hashes equal before and after; `heimdall doctor` clean.
  - Through Slurm, in scratch: the Demo's `jets single` ends `done`; the drill `successor` passes, and how long the successor waited is written here (I-307's real proof).
- **The way back:** the checkout at `heimdall-2-final`; the two pixi files restored, `pixi install`.
- **Check:** the commands' output, in this log.
- **Blocked by:** P1c.
- **Log:**

### ⏸ P2b · `hpc`'s work dirs (S)

- **Acceptance:**
  - Which of the two registered work dirs, on your word; the study's has 32 uncommitted changes, committed there first by path, if you say so (Q2's rule). 2.7 GB of records: the backup stays on `hpc`'s disk, as your removable drive is not there.
  - P1a to P1c for each, by the same script: dry run on a copy, the original, the checks. Expected: 16 and 6 Runs, 22 and 0 errand files.
  - `machine.toml` and each `heimdall.toml` there read by the new tree with no key refused; a key that is, is shown to you, not changed.
  - The sync tried once each way with this PC afterwards (A3 ends here for `hpc`).
  - The drills' worktree `~/Github/Heimdall-3` removed (`git worktree remove`), and `venv3` unless P2a kept it.
- **Check:** as P1.
- **Blocked by:** P2a.
- **Log:**

### ⏸ P2c · `param` (M)

- **Acceptance:**
  - `squeue` empty; the checkout pulled, fast-forward only. The image is not rebuilt, so its apps stay.
  - The image's venv is there since round 66 (`~/Himinbjorg/venv-image`) and `heimdall` finds it by itself; its list compared with `[base] pypi`. A wheel that is missing comes by `hpc`, since PyPI does not answer from `param`: named, with its size, before it is fetched.
  - Hashes of the image's apps equal before and after; the Demo's `jets single` through Slurm, from the image, ends `done`.
  - Its registered work dir as P2b: 2 Runs, 20 errand files. The demo beside it, 1 Run, not registered: on your word.
  - The sync tried once; the drills' clone `~/Github/Heimdall-3` looked at, then removed (a clone, as git 1.8 has no worktrees).
  - `shards` there stays waived; tried again only if three nodes have room: `SHIM=~/bin/heimdall tests/drills/run.sh param shards --spread --wait 7200`.
- **The way back:** the checkout at `heimdall-2-final`; the old tree does not read the venv.
- **Check:** as P2a.
- **Blocked by:** P2b.
- **Log:**
