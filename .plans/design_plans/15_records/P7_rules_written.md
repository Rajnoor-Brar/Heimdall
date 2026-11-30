# P7 The rules written down once · S

Closes the rest of R11, and R15 and R4. Blocked by: P2–P6.

**Acceptance:**
- `docs/live/records.md`, which P1–P6 have been filling, states, with the code that owns each:
  - **Formats:** JSON for records a program reads, JSONL for anything appended, TOML for what a person reads or edits, CSV for tables, text for logs.
  - **Versions:** a record a reader acts on is refused when it is newer or has no version (`record.check_format`). A shared registry entry is shown and never acted on. A stream or log is shown as far as it is understood, and said to be newer. A table is refused when its format differs.
  - **Paths:** a work dir's record names paths relative to its tree, or portable; the registry names absolute ones.
  - **Times:** ISO 8601 UTC in a record, epoch seconds in a live stream or entry, local time in a file's name; `fileio` has one helper for each direction.
  - **Writers:** `fileio`, and the two exceptions with their reasons.
  - **Ownership:** the map's "one point, five accounts" table.
  - **`outputs`:** the `mark` file, not `tag` (R4), under Stable pages need.
- The attempts' `v` and the library index's `v` are read by the rule for logs: a newer line is shown and said to be newer.
- `record_snapshot.py:222`'s docstring says `mark`'s format is `record.FORMAT`.

**Files:** `docs/live/records.md`, `record.py`, `library.py`, `record_snapshot.py`; tests.

**Seams:** `tests/runner/test_library.py` and the attempts' tests, each with a line of `v` 2; `test_docs` for the live doc's links.

**Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_library.py tests/runner/test_docs.py`, then the round's two suites (`work.md` § The suites).
