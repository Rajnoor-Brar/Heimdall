# Phase 1 · The own-folder rule

### Step 1.1 · `library.own_folder`; the rule in `_planned_points` (S)
- **Acceptance:** R1–R3. A Run made with `library = false`, then run again with `library = true`: its points plan as its own, its complete points are skipped, it draws as before, R2's line is printed once, and no file under its folders changes (sha256 of the tree before and after, but for the run's own records of the new run). A new point of that Run (none of its own yet) is pooled.
- **Files:** `framework/runner/library.py` (`own_folder`, beside `linked` `:76`), `framework/runner/cli.py` (`_planned_points` `:509`, the run's start and `--plan` for R2); `docs/live/library-default.md` (begun); `tests/integration/test_library_share.py`, `tests/runner/test_library.py`.
- **Test seam:** real runs of the template in `test_library_share.py` (`:20-26`).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_library.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_library_share.py`
- **Blocked by:** 0.1.

## Log
