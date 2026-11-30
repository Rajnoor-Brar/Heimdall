# P8: the rules written once (design P7; R4, R11, R15)

Live doc: `docs/live/records.md`, completed here.

## P8.1 The rules in the live doc; `mark`'s docstring (S) · R4, R11, R15
- **Acceptance:** `docs/live/records.md`'s Now holds states each rule, with the code that owns it:
  - **Formats:** JSON for records a program reads, JSONL for anything appended, TOML for what a person reads or edits, CSV for tables, text for logs.
  - **Versions:** a record a reader acts on is refused when newer or unversioned (`record.check_format`). A registry entry is shown and never acted on (`RunEntry.newer`). A stream or log is shown as far as it is understood and said to be newer. A table is refused when its format differs (`stats.table`).
  - **Paths:** a work dir's record names paths relative to its tree, or portable; the registry names absolute ones.
  - **Times:**
    - ISO 8601 UTC in a record (`record.now`);
    - epoch seconds in a live stream or entry;
    - local time in a file's name;
    - one helper each way in `fileio` (`iso(t)`, `epoch(text)`), used by the readers that convert today (`grep -rn "fromisoformat\|isoformat\|strptime" framework/runner`).
  - **Writers:** `fileio`, and its exceptions (`shellrc`'s symlink and mode, `record_snapshot`'s staged folder).
  - **Ownership:** the audit map's "one point, five accounts" table.
  - **Costs:** 07 §2's per-point figures, and the run log's after P2.

  **Stable pages need:**
  - `outputs`: `mark`, not `tag` (R4), and the layout's `folder`;
  - `provenance`: format 3, `folder`, `roots`, `mark`'s format;
  - `events`: `KINDS`, what the run log and the hub keep;
  - `live-runs`: `configuration_folders`, the one-writer rule.

  `record_snapshot.py:222`'s docstring says `mark`'s format is `record.FORMAT`.
- **Files:** `docs/live/records.md`, `framework/runner/fileio.py`, the time readers found, `record_snapshot.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_fileio.py tests/runner/test_docs.py`
- **Seam:** `fileio.iso`/`epoch` round-trip; `test_docs` for the live doc.
- **Blocked by:** P1–P7.
- **Log:**
  - 2026-11-30, c749c2a: the round-trip test failed first (no `iso`). The time converters found: `record.now`, `plotdoc`'s two `written`, `house_status._local`; `date.today()` writers are days, left. `_local` now reads a zoneless time as UTC, not local (records always carry the zone). The rules are a `### The rules` part of Now holds. Check: 643 passed.
  - 2026-11-30: blocked by P4.1.

## P8.2 The attempts' and the library index's `v` read by the rule (XS) · R11
- **Acceptance:**
  - `record.attempts` and `library.entries` keep a line whose `v` is above their version (`ATTEMPT_VERSION`; a new `library.INDEX_VERSION = 1`, replacing the two literals), as today.
  - `heimdall status` and `heimdall library list` say `(a newer Heimdall's lines: shown as far as they are understood)` once.
- **Files:** `framework/runner/record.py`, `library.py`, `house_status.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_attempts.py tests/runner/test_library.py tests/runner/test_house.py`
- **Seam:** an `attempts.jsonl` and a `points.jsonl`, each with a `v: 2` line.
- **Blocked by:** P4.3.
- **Log:**
  - 2026-11-30, c16cd58: both tests failed first (no note; no `INDEX_VERSION`). `record.newer_lines` and `NEWER_LINES`; the note is in `heimdall show`'s and `heimdall log`'s point views and `library list`. The live doc went in by an amend of the same commit, its first edit having missed. Check: 78 passed.
  - 2026-11-30: blocked by P4.1.

**The round's end:** the fast suite, then the slow suite alone. Both counts in Progress, and the one report (00_Plan).
