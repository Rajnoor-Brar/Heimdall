# P1: the fitted frame

Verified when 30 running points render within a 24-row console with the keys hint on its last row.

## P1.1 The test, failing · XS
- **Acceptance:** a test renders `LiveView.render()` for 4, 8 and 30 running points (two tools each) into a 100×24 console. It asserts at most 24 rows and the keys hint on the last row, and fails today (17, 33 and 121 rows).
- **Files:** `tests/runner/test_live.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py -k fits` fails on 8 and 30 points.
- **Seam:** `LiveView.render`, built as `object.__new__(watch.LiveView)` with `state`, `hint` and `frame` set, as the audit's probe did, or through the constructor if it takes a console.
- **Blocked by:** none.
- **Log:**
  - 2026-11-25:
    - `test_the_live_view_fits_its_console_with_the_keys_on_the_last_row[4, 8, 30]` is added to tests/runner/test_live.py.
    - It renders through the helper `rendered(points, height, width)`: an `object.__new__(LiveView)` with `console`, `state`, `hint` and `frame` set, fed real event dicts.
    - Check: 1 passed (4 points: 17 rows), 2 failed (8 points: 33 rows, 30 points: 121), as the audit measured.
    - Today's 4-point rows at height 60 were captured for P1.2's "unchanged" case: 17 rows, four headings `point n/4: pdf_0k · 0n:00`, each with two tool rows, a blank, then the keys.

## P1.2 The frame fitted to the height · S
- **Acceptance:**
  - `render` reads `console.size.height` and lays out: the summary line; then points in full while they fit; when they do not, every point on one line, longest-running first; then `… and N more` if even those do not fit; the keys hint always last;
  - `Live(…, vertical_overflow="crop")` stays as a guard only;
  - a resize redraws to the new height on the next refresh.
- **Files:** `framework/runner/watch.py` (`LiveView.render`, `:513-545`; the `Live` call, `:449`), `tests/runner/test_live.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py`.
- **Seam:** P1.1's test, now passing, plus one at height 10 (the summary and the keys only) and one at height 60 (4 points in full, unchanged from today's rows).
- **Blocked by:** P1.1.
- **Log:**
  - 2026-11-25: `render` reads `console.size.height` each refresh; `State.ended` counts ended points by verdict, `State.summary` writes the line; `_full` (as before), `_short` (one line a point, longest-running first, its slowest tool), `… and N more`; `FEWEST = 4`; `Live(…, vertical_overflow="crop")`. Seam: P1.1's 4/8/30 pass at height 24; height 7 shows only the summary and the keys; height 10 shows 4 one-line points; height 60 shows today's 17 rows under the summary and a blank. A summary-count test added. Check: test_live.py 65 passed. Deviation: the seam's height 10 → 7, in Implementation_Notes.md. Live doc `docs/live/live-view.md` created. Phase suite (`-m "not slow"`): 2842 passed, 1 failed, test_status's live-view test, which read the first line as a point's heading; it now reads the summary first (2 skipped as complete: done 2/4), and test_status with test_live passes, 105.
