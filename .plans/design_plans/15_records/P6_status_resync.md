# P6 The status reader recovers a cut line · S

Closes R8 on the runner's side. Blocked by: none. With E at (a), `Status.hh` is not touched, so nothing is rebuilt.

**Acceptance:**
- In `status.Reader._lines`, a status line that does not parse is cut again at its last `{"t": `. That tail is tried as a line, and the head is counted as lost.
- The count goes into the tool's result in the attempt and in `provenance.json`'s result, as `status_lines_lost`, only when it is above zero. This is not an identity part: results are outside the identity.
- A new issue is filed for the next App_Pythia rebuild made for another reason: `Status.hh` cuts a message so every line fits PIPE_BUF, and sends `dropped()` in its last `summary`.

**Files:** `status.py`, `execute.py` (the result's field), `docs/live/records.md`, `.plans/Issues.md` (the new issue); tests.

**Seams:** `tests/runner/test_status.py`: a cut line followed by a whole one; a line cut with no later `{"t": `; the count in the result.

**Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_status.py tests/runner/test_logging.py`.
