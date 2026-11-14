# Phase 2 · Readers, `--why`, `diff`

### Step 2.1 · `serials.resolve`; every reader through it (S)
- **Acceptance:** R6–R8. `plot`, `rank`, a compare sibling and `results.load` take the matching Run, else this file's last with the line, else today's refusal; `results.load` of a no-serial configuration returns its points (design finding #3's probe, as a test); a missing executable does not stop `results`; `--why` names the nearest Run's differing parts; `heimdall diff` compares a failed point from `config/`.
- **Files:** `framework/runner/serials.py`, `framework/runner/cli.py` (`:2082-2085`, `--why`), `framework/runner/plotdoc.py` (`:94-95`), `framework/runner/results.py`, `framework/runner/diffcmd.py` (`:97-100`), and each caller `grep -n "serials_taken\|run_dir(" framework/runner/*.py` finds, named in the commit; `docs/live/auto-serial.md`; `tests/runner/test_serials.py`, `tests/runner/test_diff.py`, the `results` tests (`grep -rln "results.load\|results.manifest" tests`).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_serials.py tests/runner/test_diff.py tests/runner/test_library.py tests/runner/test_house.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py`
- **Blocked by:** 0.1.

## Log
