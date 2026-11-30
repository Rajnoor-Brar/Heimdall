# P7: the status reader recovers a cut line (design P6; R8; gate E)

Live doc: `docs/live/event-volume.md`. Now holds: a cut status line is resynchronised at its last `{"t": `, and the loss is counted in the tool's result as `status_lines_lost`.

## P7.1 Resynchronise, and count (S)
- **Acceptance:**
  - In `status.Reader._lines`, for the status fd, a line that does not parse is cut at its last `b'{"t": '` after position 0. The tail is tried as a line, and the head counts as one lost line. A line with no such mark counts as one lost line.
  - The count is in `Reader.reported()` as `status_lines_lost` when above zero, so it reaches the attempt's tool record and `provenance.json`'s result. Results are outside the identity.
- **Files:** `framework/runner/status.py`; `docs/live/event-volume.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_status.py tests/runner/test_logging.py`
- **Seam:** `test_status.py`, a reader on a real pipe:
  - the first 3,000 bytes of a long `log` line with no newline, then a whole `xsec` line: the `xsec` is emitted, and `status_lines_lost` is 1;
  - a bad line with no mark: one lost, nothing emitted.
- **Blocked by:** P2 (the same function, after P2.3–P2.4).
- **Log:**
  - 2026-11-30, 4ccfcd0: the test failed first (no `xsec` read). One test holds both seams: a cut line then a whole `xsec`, then a bad line with no mark; `status_lines_lost` is 2. A blank status line is skipped, not lost. Check: 66 passed.

## P7.2 The source's fixes filed (XS)
- **Acceptance:** `.plans/Issues.md` gains I-204, "`Status.hh` and App_Pythia at the next rebuild", P3, open, held until a rebuild of App_Pythia is made for another reason (the invariants). It asks for three things:
  - `Status::Reporter::send` cuts a message so its line fits PIPE_BUF;
  - it sends `dropped()` in the last `summary`;
  - App_Pythia's running `xsec` is throttled as `progress` is (`App_Pythia.cc:308-309`).

  Done when: built, and a status line over PIPE_BUF arrives whole.
- **Files:** `.plans/Issues.md`.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_docs.py`
- **Seam:** none (a record).
- **Blocked by:** none.
- **Log:**
  - 2026-11-30, 68ed853: I-204 filed in `.plans/Issues.md` under Session and CLI, beside I-203. `test_docs`: 637 passed, 2 failed — the blocker's rank table (uncommitted `fileio` in `RANKS`) and a stale map, regenerated in the same commit.
