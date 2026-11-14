# Phase 4 · `[errand].name` optional; the round's end

### Step 4.1 · An errand's name from its configurations (S)
- **Acceptance:** R9, R10, each row of Functional §2. The log lists the 41 readers of `errand.name` (`grep -n "errand.name" framework/runner/*.py`) as per configuration or errand-level; each errand-level one refuses with `None`.
- **Files:** `framework/schema/run.toml` (`:99-101`), `framework/runner/config.py`, the errand-level readers (`plotdoc.write_across`, the compare figures, `heimdall ls`, `status`, `rank <A>/<E>`, `report <A>/<E>`, and any the grep finds); `docs/live/presets.md`; `tests/runner/test_config.py`, `test_across.py`, `test_status.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py tests/runner/test_across.py tests/runner/test_status.py -k name`
- **Blocked by:** 0.1.

### Step 4.2 · The live doc, the full suite, the report (XS)
- **Acceptance:** `docs/live/presets.md` complete (Now holds · No longer holds `Metric.default`, the code's default report · Decisions R1–R10 · Stable pages need); the fast suite, then the slow suite alone, against 0.1; Progress current; the report.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 3.1, 4.1.

## Log
