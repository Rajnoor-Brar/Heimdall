# Round 63 · The round's end and ⏸ M2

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
- **Log:** 2026-12-20 · the old fast suite at overhaul `c80165b8`: 5218 passed, 18 failed, 6 skipped, 173 deselected; the old slow suite at `38a41a8e`: 160 passed, 13 failed; `tests3` at `38a41a8e`: 946 passed, 7 skipped; `tests3 -m slow` at `38a41a8e`: 7 passed. Every failure fails the same on `main` (Implementation_Issues: the 2026-12-16 checkpoint's draw default, the editor schema, the renamed commands). After the fast run only the issue-number comments and the generated docs changed in the old tree, and their tests passed again (`test_errand_file.py`, `test_groups`' own part). `main` merged (`de1459b1`); `lint-imports` 3 kept; `docs/MAP.md` regenerated (`c80165b8`). Every run since the wire test took the PC down is under `systemd-run --user --scope -p MemoryMax`.

### PM2 · M2, prepared, then ⏸ (S)

RQ7 a: M2 stays a stop. You use the app on a live run before round 64 starts. Q5 a sets where.

- **Acceptance:**
  - **Two live runs to watch**, each started by the round and left for you, with the `HEIMDALL_*` roots in scratch:
    - direct: M1's copy (`~/Himinbjorg/forge/scratch/v3/m1/`, its `roots.sh`, a fresh name), the configuration M1 ran, at 5,000 events a point. Its README names it; this file does not (the invariants);
    - emulated Slurm: P7e's harness as a script, `tests3/m2/slurm_demo.sh`, running `Demo/jets` with two foreman jobs at 5,000 events a point.
  - **`m2/README`** in `~/Himinbjorg/forge/scratch/v3/m2/`: the commands that start each run again, the commands that open the app on it (`env/heimdall3`, `env/heimdall3 runs -w <AER>`), and the keys to try: each tab, `m` for a number's method, an ask (`p`, then `r`), a task's logs, and the Slurm run's `kill -9` of a foreman job, to watch its tasks go back.
  - **Neither the original work dir nor any live file is written** (their mtimes are equal before and after, as M1 checked).
  - **The state for you.** 00_Plan's Progress says where the runs are, how to start them, and what the round's snapshot tests already cover. Then the round stops: ⏸ M2.
- **Check:** both runs reach `done` once under the round (their `attempts.jsonl` `end` lines); `m2/README` exists.
- **Files:** `tests3/m2/slurm_demo.sh`, `docs/live/overhaul.md` (how to open the app).
- **Seam:** you, on the app.
- **Blocked by:** the round's end.
- **Log:** 2026-12-20 · `b40c0201` · checked: the direct Run on M1's copy (roots `m1/m2direct/`, 2 points × 5,000 events) and the emulated Slurm Run (`tests3/m2/slurm_demo.sh slurm`: Demo/jets pdf, 4 points × 5,000, jobs 1000 the overseer, 1001 f02, 1002 f01) each ended `done` once; `m2/README` written; the original work dir and the live files unwritten (no file newer than the stamp; `machine.toml`, `recipes.toml`, `workdirs.toml` mtimes equal). Off the plan: Demo/jets `pdf`, not `single` (two foreman jobs need two points); a task's logs are not in the app (Issues). ⏸ M2.
