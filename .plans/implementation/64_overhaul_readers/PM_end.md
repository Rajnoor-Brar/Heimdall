# Round 64 · The round's end

- **Acceptance:**
  - If `main` moved, it is merged into `overhaul`, with each changed copy ported (`test_copies` green).
  - At the round's last commit, each alone, with the counts in 00_Plan's Progress: the old fast suite; the old slow suite; `$T3 tests3`; `$T3 -m slow tests3`. After P0d, the old suites have no failure but a `blocked` one named.
  - After the slow suites, no process of a test is left (`pgrep -af "forge/scratch/v3"` finds nothing but a run PM2 left).
  - The emulated drills' report (P7d1); the real ones are round 66's last phase.
  - The round's one report.
- **Check:** `$LIGHT python -m pytest -q -m 'not slow'`; `$LIGHT python -m pytest -q -m slow`; `$T3 tests3`; `$T3 -m slow tests3`; `pgrep -af "forge/scratch/v3"`.
- **Blocked by:** every step done or `blocked`.
- **Log:** 2026-12-20 done. `main` merged into `overhaul` (`6e139fb9`); `test_copies` failed on the moved `tests/integration/test_plot_stage.py` blob, ported as a blob alone (`bf0c4ea1`: the marks test is among round 65's postponed), 4 passed. Old fast at `bf0c4ea1`: 5236 passed, 4 failed: the cap of `live/overhaul.md` and the stale MAP (this round's doc lines; `c2e2dc63` splits out `overhaul-readers.md`, `test_docs` 760 passed), `test_launch`'s account test and the marks test (both pass alone; Implementation_Issues). Old slow at `c2e2dc63`: 173 passed. `tests3` and `tests3 -m slow` (the same `framework3/`, `tests3/` since `28201c54`): 2369 passed, 2 failed (P10b's log); 114 passed. `pgrep -af forge/scratch`: nothing. The drills' emulated report: P7_drills' log. The state for the next session: Implementation_Notes.
