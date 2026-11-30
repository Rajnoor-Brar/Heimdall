# P5 One contract and one encoder for events · M

Closes R9, R11 for the event stream, R10 and I-184. Blocked by: P3, for `fileio.encode`.

**Acceptance:**
- **`events.KINDS`:** each kind of the stream (`run`, `point`, `tool`, `exit`, `phase`, `progress`, `xsec`, `log`, `summary`, `line`, `note`, `say`, `step`, `parallelism`, `dropped`, `snapshot`, and any kind the pickup's grep finds) with its required fields. The module's docstring points at it rather than listing the kinds again. A test wraps the bus in the fast suite's integration runs and fails on an event whose kind is not in the table, or which lacks a required field.
- **One encoder:** the Hub, `Journal` and `RunLog` all encode with `fileio.encode`. The Hub's serving thread ends a client on any exception, not only `OSError`, and logs why in the run's log.
- **The version is read:** `watch` and `heimdall log` say `(a newer Heimdall's stream: shown as far as it is understood)` once, for an event with `v` above `events.VERSION`, and go on.
- **I-184:** `status.jsonl` is one file a run, its earlier runs moved to `log/` as `run.jsonl`'s are (`events.kept_before`). `watch --file` reads one run, and the roughly ten tests that read the file move with it.

**Files:** `events.py`, `watch.py`, `cli_house.py`, the tests that read `status.jsonl`; `docs/live/records.md`, and a live doc for `events` if the stream's Now holds changes; tests.

**Seams:** `tests/runner/test_runlog.py`, `test_status.py`, the watch tests; a new test that emits a `Path` and one with `v` 2.

**Check:** `python -m pytest -q -p no:cacheprovider tests/runner -k "runlog or journal or watch or events or status"`, then `python -m pytest -q -m 'not slow'`.
