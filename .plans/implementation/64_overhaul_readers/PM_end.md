# Round 64 · The round's end

- **Acceptance:**
  - If `main` moved, it is merged into `overhaul`, with each changed copy ported (`test_copies` green).
  - At the round's last commit, each alone, with the counts in 00_Plan's Progress: the old fast suite; the old slow suite; `$T3 tests3`; `$T3 -m slow tests3`. After P0d, the old suites have no failure but a `blocked` one named.
  - After the slow suites, no process of a test is left (`pgrep -af "forge/scratch/v3"` finds nothing but a run PM2 left).
  - The drills' report (P7d2), or the round stopped before it (Q6 a) with the state written for the next session.
  - The round's one report.
- **Check:** `$LIGHT python -m pytest -q -m 'not slow'`; `$LIGHT python -m pytest -q -m slow`; `$T3 tests3`; `$T3 -m slow tests3`; `pgrep -af "forge/scratch/v3"`.
- **Blocked by:** every step done or `blocked`.
- **Log:**
