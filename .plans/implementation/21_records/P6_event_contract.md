# P6: one contract and one encoder for events; I-184 (design P5; R9, R10, R11 for events)

Live doc: `docs/live/records.md`, plus `docs/live/event-volume.md` for what a newer stream does. Now holds: `events.KINDS` is the contract; one encoder; a newer stream is shown and said to be newer; `status.jsonl` is one file a run, with `log/` as `run.jsonl` has. Decision note V467 (the journal as one file a run, I-184).

## P6.1 `events.KINDS`, checked at every emit in the suites (M)
- **Acceptance:**
  - `events.KINDS: dict[str, frozenset[str]]` holds every kind emitted, with its required fields beyond the envelope. The list comes from a grep of every emitter: `grep -rn '"k": "' framework/runner`, `src/Status.hh`'s kinds, the filter rules' kinds (`status.py`), `hello`, `snapshot`, `dropped`.
  - The module docstring's list of kinds points at `KINDS` and is cut to the kinds' meanings.
  - `Bus.emit` raises `ValueError` naming the kind and the missing fields only when `os.environ.get("HEIMDALL_CHECK_EVENTS")` is set. `tests/conftest.py` sets it.
- **Files:** `framework/runner/events.py`, `tests/conftest.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner -m 'not slow' -x`, which checks every emit in the runner's tests.
- **Seam:** an emit of an unknown kind, and one missing a required field, raise under the variable and pass without it.
- **Blocked by:** P2 (its new event fields: `repeats`).
- **Log:**
  - 2026-11-30, 98bab9f: the test failed first on the old code. A tool's own status line is passed on unchecked (`events.foreign`, around the status fd's emits), since `src/Status.hh` lets a tool's kinds grow and a test sends a `novel` kind. With the check on, the runner suite: 3095 passed, 3 skipped, no emit refused.
  - 2026-11-30: blocked by P4 (the plan's map).

## P6.2 One encoder (S) · R9
- **Acceptance:**
  - `Journal`, `RunLog` and the `Hub` encode with `fileio.encode`.
  - The Hub's serving thread ends a client on any exception, and says so in the run's log through a `say` on its bus when it has one, else to stderr.
- **Files:** `framework/runner/events.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runlog.py tests/runner/test_runs.py tests/runner/test_detach.py`
- **Seam:** an event holding a `Path`, emitted with a Journal, a RunLog and a connected hub client: each writes or receives it as text, and the run goes on.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-30, 8274ec6: the test failed first on the P6.1 code (a `TypeError` in the encoder). `Hub.tell` is set to the bus's `say` by `session` and `cli_plot`. Check: 172 passed.
  - 2026-11-30: blocked by P4.1.

## P6.3 A newer stream is said to be newer (XS) · R11 for events
- **Acceptance:** `watch` (following live, and `--file`) and `heimdall log` say `(a newer Heimdall's stream: shown as far as it is understood)` once, at the first event whose `v` is above `events.VERSION`, and go on.
- **Files:** `framework/runner/watch.py`, `cli_house.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runlog.py $(grep -rln "watch --file\|follow_file\|replay" tests/runner | tr '\n' ' ')`
- **Seam:** a `run.jsonl` with one `v: 2` event, read by `heimdall log` and replayed by `watch --file`.
- **Blocked by:** none.
- **Log:**
  - 2026-11-30, 139dd4a: the test failed first (no `NEWER`). One helper, `watch.show`, says it before the first newer event, for `follow`, `follow_events`, `follow_file` and `heimdall log`. Check: 161 passed.

## P6.4 I-184: `status.jsonl` is one file a run (M) · R10
- **Acceptance:**
  - `Journal.__init__` moves an existing `status.jsonl` holding a run into `log/` by `events.kept_before`'s rule, as `RunLog` does, named so as not to collide with `run.jsonl`'s: `log/status-<t>.jsonl`. `kept_runs` and `kept_before` take a prefix. It keeps `log.runs - 1` of them.
  - `watch --file …/status.jsonl` reads the one run it holds.
  - The tests that read `status.jsonl` (`tests/support.py` and the files `grep -rln "status.jsonl\|journal" tests` lists) are moved to read one run a file.
- **Files:** `framework/runner/events.py`, `watch.py`, `session.py` if it opens the journal differently; `tests/support.py` and those test files; `docs/live/records.md`.
- **Check:** `python -m pytest -q -p no:cacheprovider $(grep -rln "status.jsonl\|journal" tests | tr '\n' ' ')`
- **Seam:** two runs of one configuration with `--journal`: `status.jsonl` holds the second, and `log/status-<t>.jsonl` the first.
- **Blocked by:** P6.2.
- **Log:**
  - 2026-11-30, 669bc2a: the journal test failed first (`Journal` took no `runs`). Found: a sweep's next journal is now replaced by a rename, and a new file larger than the old one was read from the old offset; `watch --file` now notices another file at the path (its inode), a test that failed without it. Earlier runs are `status-<t>.jsonl`, and `kept_runs` globs `[0-9]*` for run.jsonl's, so neither cuts the other's. Check: 304 passed.
  - 2026-11-30: blocked by P6.2.

**At P6's end:** ruff, mypy, and the fast suite (00_Plan).
