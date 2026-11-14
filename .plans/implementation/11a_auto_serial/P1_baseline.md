# Phase 1 · The baseline

### Step 1.1 · `serials.baseline_parts`, `baseline` (M) ⏸
- **Acceptance:** R1. From fixture configs copied and edited in scratch: a swept value's card line changed gives one fingerprint; a base card's line, `events`, or an executable's sha256 changed gives two; `[plot]`, a title, `description` or the file's path gives one; a `@generator` chain lists every tool it can choose. `test_identity_golden.py` unchanged. `docs/live/auto-serial.md` begun.
- **Files:** new `framework/runner/serials.py`; new `tests/runner/test_serials.py`; `docs/live/auto-serial.md`.
- **Test seam:** `serials.baseline` over `config.load` of scratch copies of `tests/fixtures/work/configs/Demo/*.toml`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_serials.py tests/runner/test_identity_golden.py tests/runner/test_imports.py`
- **Blocked by:** 0.1.
- **⏸** `serials.baseline_parts` of A2's configuration, printed to `forge/scratch/11a/parts.json`, shown in this log (its path and the parts' top-level keys and sizes; the study not named).

## Log
