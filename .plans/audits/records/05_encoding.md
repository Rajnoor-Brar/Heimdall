# Encoding, versions, paths and times

## R11 Six version counters, four policies, three never read · medium · confirmed by reading

| Counter | Carried by | Value | When it is read |
|---|---|---|---|
| `record.FORMAT` | `points.json`, `provenance.json`, `identity.json`, `plot.toml [source]`, `mark` | 2 | A missing or newer one is refused (`record.check_format`). |
| `stats.table.FORMAT` | the sidecar of `statistics.csv` | 3 | No sidecar is read as 1; another format is refused (`stats/table.py:171-180`). |
| `runs.VERSION` | a registry entry's `v` | 2 | A newer entry is listed and never acted on (`RunEntry.newer`). |
| `events.VERSION` | every event's `v` | 1 | Never read. `watch` would follow a newer stream as if it were this one. |
| `record.ATTEMPT_VERSION` | an attempt's `v` | 1 | Never read. |
| the library index's `v` | each line of `points.jsonl` | 1, a literal (`library.py:190`, `:210`) | Never read. |
| the status protocol | `src/Status.hh` | none | An unknown kind is kept and ignored (`Status.hh:13-14`). |

The first three policies each make sense for their file:
- **refuse** a record a reader acts on;
- **refuse** a table whose columns changed;
- **show but do not act** on a shared registry.

What is missing is the rule that says which policy a new file takes. Three counters are written and never read. And `mark` carries `record.FORMAT`, while its docstring (`record_snapshot.py:222`) and `provenance.md` say `format = 1`.

**Check that closes it:**
- one rule, in a doc, giving each kind of file its policy;
- each reader follows the rule for its file, with the events stream read as "show what it can, say it is newer";
- `mark`'s docstring corrected.

## R12 Paths in four forms · medium · confirmed by reading · R1 is its harmful case

| Form | Where |
|---|---|
| portable (`{work}/…`, `{apps}/…`, `paths.portable`) | `provenance.json`, identities, an `exec` step's stamp (`execute.py:656`) |
| absolute | `points.json` (R1), a registry entry's `records`, `work`, `checkout` and `log`, the `run started` event's `record` |
| relative to `records/` | the library index's `run` (`library.py:191`) |
| relative links | a library point's `points/<name>` (`../../../library/<key16>`) |

The registry is machine-local by nature, so its absolute paths are right. A work dir's records travel with the work dir, so theirs should not depend on where it sits.

**Check that closes it:** the rule is "a record in a work dir names a path relative to the tree it is in, or portable; the registry names absolute ones". `points.json` follows it (R1).

## R13 Eight hand-written atomic writes · low · confirmed by reading · overlaps I-197

`record.write_atomic` (`record.py:519-525`, 29 call sites) is the writer. Written again by hand:
- `runs._write`;
- `workdirs.save`, with a fixed `.tmp` (R6);
- `plotdoc`'s five `.partial` sites (`:145`, `:617`, `:640`, `:661`, and `:895`);
- `report_sources.py:441`;
- `events.RunLog._compacted`;
- `tools_check.py:142`;
- `shellrc._write`, which keeps a file's mode and a symlink's target;
- `record_snapshot`'s staged folder.

The last two have a reason to differ. The rest differ only by accident:
- fixed temporary names (`.partial`, `.tmp`) that two processes would share;
- whether a failed write cleans up after itself.

None fsyncs. On ext4's default `data=ordered` with `auto_da_alloc`, a rename that replaces a file is safe across a crash, so this is noted, not a defect. A study on a filesystem without that guarantee (some network filesystems) could keep an empty file after a power cut.

**Check that closes it:** one `write_atomic(path, text, *, mode=None)` with a per-process temporary name and cleanup on failure. Every writer above but the staged folder goes through it, and a test fails a write half-way and finds no temporary file left.

## R14 JSONL readers skip a bad line without saying so · low · confirmed by reading

`record.attempts` (`record.py:235-240`), `events.last_run` (`events.py:281-286`), the run-log readers and `library.entries` pass over a line that does not parse.
- **A torn last line** after a kill is expected and harmless.
- **A bad line in the middle** means something else wrote the file or the disk failed, and nothing says so.
- R3 is where this costs something.

**Check that closes it:** one `read_lines(path) -> (rows, skipped)`. A reader that shows the file says how many lines it passed over, unless only the last line was bad.

## R15 Times in three forms · low · confirmed by reading

| Form | Where |
|---|---|
| ISO 8601, UTC, to the second (`record.now`) | `provenance.json` started and finished, attempts, the library index's `at`, a point lock's `since` |
| epoch seconds, a float to the millisecond | events' `t`, a registry entry's `started`, `finished`, `resumed`, `forgotten`, `began`, the control file's `at` |
| local time in a name | `log/<YYYYmmdd-HHMMSS>.jsonl` (`events.py:252`) |

Each choice fits its use:
- a record a person reads takes ISO;
- a live stream that subtracts times takes epoch;
- a file name sorts by local time.

So the rule is sound, but it is written down nowhere, and each reader converts the form by hand.

**Check that closes it:** the rule is written in the records page, with one helper for each direction. No stored form changes.
