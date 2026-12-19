# Round 62 · The round's end and ⏸ M1

### The round's end

- **Acceptance:**
  - If `main` moved, it is merged into `overhaul`, with each changed copy ported (`test_copies` green).
  - At the round's last commit, each alone, with the counts in 00_Plan's Progress:
    - the old fast suite;
    - the old slow suite;
    - `$T3 tests3`;
    - `$T3 -m slow tests3`.
  - The round's one report.
- **Check:** `$LIGHT python -m pytest -q -m 'not slow'`; `$LIGHT python -m pytest -q -m slow`; `$T3 tests3`; `$T3 -m slow tests3`.
- **Blocked by:** every step done or `blocked`.
- **Log:**
  - 2026-12-19, at overhaul 9b403ddc: `main` moved only in `.plans/` (14 log commits), so nothing to merge. Each alone: the old fast suite 18 failed / 5204 passed / 6 skipped (27 min) and the old slow suite 13 failed / 160 passed (17 min), each equal to round 61's baseline at 8ad17371, every failure main's own (I-270, I-271, I-273); `$T3 tests3` 838 passed, 4 skipped (217 s); `$T3 -m slow tests3` 4 passed (263 s). lint-imports 3 kept; the old tree unchanged since 8ad17371.

### PM1 · M1, prepared, then ⏸ (S)

RQ6 a: the developer named the work dir and its Pythia errands. The name is in the developer's memory, not here (the invariants: never name a real study). The session reads it from there.

- **Acceptance:**
  - **The copy.** The work dir is copied into `~/Himinbjorg/forge/scratch/v3/m1/work/` with `rsync -a`, leaving out `records/`, `results/` and `.cache/`. The original is read only: its file count and newest mtime are equal before and after the copy, and nothing is written there at any point.
  - **Roots in scratch.** Both runs set the `HEIMDALL_*` roots into `forge/scratch/v3/m1/`, as `tests/conftest.py` sets them, with a work-dir registry of their own there. Neither Himinbjorg's `workdirs.toml` nor any live file is written (their mtimes are equal before and after).
  - **The two runs.** The configuration is the Pythia errand with the fewest points. It runs at `-D errand.events=5000` (F1), on the copy unedited:
    - the old `heimdall run`, from the worktree's `framework/bin/heimdall`, into `m1/old/`;
    - `env/heimdall3 run … --wait`, into `m1/new/`.
  - **The comparison.** `tests3/m1/compare.py <old> <new>` compares, point by point:
    - identities and seeds;
    - verdicts;
    - products: YODA by values and errors, ROOT by histogram contents.
    It writes `m1/compare.txt`. Every point is equal, or the difference is in Implementation_Issues and M1 is reported `blocked`.
  - **The state for the developer.** 00_Plan's Progress says where the copy is, the command that ran it, the comparison's result, and what the developer can run on the copy themselves. Then the round stops: ⏸ M1.
- **Check:** `$PY3 tests3/m1/compare.py ~/Himinbjorg/forge/scratch/v3/m1/old ~/Himinbjorg/forge/scratch/v3/m1/new`.
- **Files:** `tests3/m1/compare.py` (no work dir's name in it: it takes paths), `docs/live/overhaul.md` (how M1 is run).
- **Seam:** a real study's configuration, run both ways.
- **Blocked by:** the round's end.
- **Log:**
