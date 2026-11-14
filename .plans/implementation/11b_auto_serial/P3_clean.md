# Phase 3 · `clean`; the round's end

### Step 3.1 · An older serial keeps its logs; live doc; the full suite (XS)
- **Acceptance:** R9. An older serial of a planned label keeps its `logs/`; another label's are removed as today; the listing says how many were kept. `docs/live/auto-serial.md` complete for both rounds (Decisions add R1–R9; Stable pages need adds `results-python` and `housekeeping`'s `clean`). The fast suite, then the slow suite alone, against 0.1; Progress current; the report.
- **Files:** `framework/runner/house.py` (`:1164-1169`), `docs/live/auto-serial.md`; `tests/runner/test_house.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_house.py -k clean`, then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 1.1, 2.1.

## Log
