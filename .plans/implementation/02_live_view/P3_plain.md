# P3: the plain view's count

Verified when a worker's plain view prints a running step's count at least every `worker_every` seconds.

## P3.1 What the plain view prints while a step runs · XS
- **Acceptance:**
  - a test feeds `PlainView` (with `every=600` and a patched clock) a step's `started` event, counts over 1,500 simulated seconds, and no end;
  - it asserts at least two count lines;
  - if it passes on today's code, the audit's 4.4 closes as "no change needed", with the test kept and P3.2 skipped (said in the log).
- **Files:** `tests/runner/test_live.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py -k plain_counts`.
- **Seam:** `watch.PlainView` with real event dicts.
- **Blocked by:** none.
- **Log:**
  - 2026-11-25: the test (`test_plain_counts_a_running_step_at_least_every_worker_every`) passes on today's code: `PlainView._tick` walks `State.running()`, which holds a stage's section beside the points, so a running step prints `[<of>] stats 200/492 0/s ETA 14:36` every `every` (3 lines in 1,500 s at every=600). The audit's 4.4 closes as no change needed; the test kept; P3.2 skipped. Check: `-k plain_counts` 1 passed. Seen: a rate under 1/s prints `0/s` (Implementation_Notes).

## P3.2 The plain view prints a running step's count · XS (only if P3.1 fails)
- **Acceptance:**
  - every `every` seconds, the plain view prints a line per running step: `<step> <done>/<total>`, plus its phase if it has one;
  - a step that ends prints its last line as today.
- **Files:** `framework/runner/watch.py` (`PlainView`), `framework/runner/progress.py` (`:61-69`, if the line is built there).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py`.
- **Seam:** P3.1's test.
- **Blocked by:** P3.1.
- **Log:**
  - 2026-11-25: skipped: P3.1 passed on today's code.
