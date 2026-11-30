---
id: live-records
summary: what a Run's records, logs and channels hold and how they are written: folder names, relative manifests, one writer, the event contract
affects: outputs, provenance, events, live-runs, run-flow
issue: I-203
---

# Records, logs and channels (live)

## Now holds

- **Every record names its Run's folder:** `points.json` and the `run started` event carry `folder`, the Run's folder as its appendixes named it (`tools_point.run_dir`), beside `run` and `serial`.
- **The registry keeps each configuration's folder** (`RunEntry.configuration_folders`, key → folder): written as the entry begins (`configure.entry_fields`, `cluster.entry_fields`) and by the Recorder at each `run started` (its `folder`, else an older event's `record`'s last part). `heimdall runs` and `status` name a configuration by it; an entry without it reads `NN_<key>` as before, else the key.

- **`points.json` names its paths relative to its Run** (format 3, `record.FORMAT = 3` for every record file): `products` and `results` relative to the results Run folder (`results/<A>/<E>/<R>`), `output` to the records one, so a library point's go through its `points/<name>` link. One reader joins them, `record.manifest_path(run_folder, text)` (`results.load`, `plot_data.recorded`); an absolute path (format 2) is read as it is, in place, never rewritten. A copied Run reads its own files. `heimdall library adopt`, the one command that rewrites a Run's `points.json`, writes it in this form (`record.relative_manifest`), its paths through the points' links.
- **`roots`** in `points.json`: the absolute records and results Run folders as written, for post tools (`{points}`, `post.py`'s docstring); Heimdall never reads it. `{points}` keeps its path, so no post stage's identity moves.
- **`config_file`** in `points.json` is portable (`paths.portable`), shown through `paths.unportable`.
- **`--plan` states what the run will write** (`session_plan.writes_line`), after its count line: `records and logs: about <size> in <files> files`, from `record.RECORD_BYTES` (40,000) and `RECORD_FILES` (15) a point, measured on a Pythia → Rivet point (audit 07 §2; `tests/integration/test_record_volume.py` holds them within a factor of two). With `logs` kept it adds `, and each tool's whole output`; with `journal`, `; the journal: about <size> for a Pythia chain`, points × events ÷ 100 ÷ threads × `record.JOURNAL_LINE` (204 B). Nothing is refused. `--journal`'s help and `KEEP_WORDS["journal"]` state its rate: about 2 MB a point per million events at one thread.
- **One writer and reader for files** (`runner/fileio.py`, rank 0, the standard library alone): `write_atomic(path, text, mode=)` writes `<name>.<pid>.<thread>.tmp` beside the file and renames it over, removing it on any failure; `append_line(path, obj, lock=)` appends one JSON line in one write, under an flock when asked; `read_lines(path)` gives a JSON-lines file's objects and how many lines were not one, a torn last line uncounted; `encode(obj)` is `json.dumps(obj, default=str)`. `record.write_atomic` is gone: every writer of a record calls `fileio.write_atomic`. The hand writers go through it too: the registry's entries (`runs._write`), a Run's report recipe (`report_sources`), the card checks' cache (`tools_check`), the run log's compaction (`RunLog._compacted`) and the plot documents (`plotdoc`'s five writers), each keeping its own failure (`False`, passed over, or raised). Two keep their own: `shellrc`, which recipes/build_stack.py loads by its path, and `record_snapshot`'s staged folder.
- **The readers say what they passed over** (`fileio.read_lines`): `record.attempts` (through `record.read_attempts`), `library.entries` and `heimdall log`'s run view read through it; `heimdall log` and `heimdall show`'s point view say `(<N> line(s) of <file> not read)` when a line was not. `events.last_run` and `watch --file` keep their own readers: one needs each line's byte offset, the other reads a growing file a chunk at a time.
- **An attempt is numbered by the last one read** (`record.append_attempt`): its `n` + 1, or 1, appended in one write (`fileio.append_line`), so a line passed over never makes two attempts one number.
- **`workdirs.toml` is changed under a lock** (`workdirs.edit()`): an flock on `workdirs.toml.lock` beside it from the read to the write, saved only when changed; `recognise` and `--forget` go through it, so two at once keep both entries.
- **The registry's writers:** a live entry is written by its worker alone (the Recorder, `jobqueue.wait_turn`), but for `runs.take_over`, which writes the worker's pid over the entry its client began. The Recorder reads the entry fresh at each write and puts only its own keys (`progress()`) over it, so a field another writer set meanwhile (`runs.update(id, held=True)`) stays; a read that finds nothing stops its writes.
- **The registry, I-197:** the queue lock is each user's own, `<runs>/.queue.<uid>.lock` (`runs.lock_file`); `runs.prune` removes this user's `*.tmp` files in the registry a day old (a write killed before its rename); the Hub's greeting names the registry resolved (`runs_folder().resolve()`), so a relative `HEIMDALL_RUNS` is not read against another folder.
- **A newer stream is said to be newer:** `watch` (live, and `--file`) and `heimdall log` show an event of a newer Heimdall's stream (its `v` above `events.VERSION`) as far as they understand it, saying `(a newer Heimdall's stream: shown as far as it is understood)` once, before the first (`watch.show`).
- **`events.KINDS` is the event contract:** every kind, with the fields it must carry beyond the envelope. `Bus.emit` checks each emit against it when `$HEIMDALL_CHECK_EVENTS` is set (`tests/conftest.py` sets it), raising `ValueError` naming the kind and the fields missing; a tool's own status line, passed on through the status fd, is not checked (`events.foreign`), since the status protocol lets a tool's kinds grow.
- **One encoder for events:** the Journal, the RunLog and the Hub write each event with `fileio.encode`, so a `Path` or any other object reaches a file or a watcher as text. The Hub's serving thread ends a watcher on any error, never the run, and says so: through `Hub.tell`, the `say` of the run's bus (`session`, `cli_plot` set it), else to stderr.
- **`status.jsonl` is one file a run** (`--journal`, V467): the Journal moves the run before to `log/status-<t>.jsonl` (`events.kept_before(path, runs, prefix="status-")`), apart from `run.jsonl`'s `log/<t>.jsonl`, and keeps `[run] log.runs - 1` of them; `kept_runs` takes the same prefix, so neither cuts the other's. `watch --file` reads the one run a file holds (an older file of many runs from its last run), and when a sweep's next journal is begun afresh after it went there (another file at that path), reads the new one from its start.
- **What a stream keeps** of a point's σ, messages and heartbeats: doc:live-event-volume.

### The rules

- **Formats:** JSON for a record a program reads (`points.json`, `identity.json`, `provenance.json`, a registry entry), JSON lines for anything appended (`run.jsonl`, `status.jsonl`, `attempts.jsonl`, the library's `points.jsonl`), TOML for what a person reads or edits (a configuration, `mark`, `workdirs.toml`), CSV for tables (`stats.table`), text for logs.
- **Versions:** a record a reader acts on is refused when newer or unversioned (`record.check_format`, `record.FORMAT`; `mark` holds it too). A registry entry of a newer Heimdall is listed and never acted on (`RunEntry.newer`). A stream or log is shown as far as it is understood and said to be newer (`watch.show`); so are the attempts' and the library index's lines (`record.ATTEMPT_VERSION`, `library.INDEX_VERSION = 1`): a line of a newer Heimdall is kept and read as far as it is understood, and `heimdall show`'s and `heimdall log`'s point views and `heimdall library list` say `(a newer Heimdall's lines: shown as far as they are understood)` once (`record.newer_lines`). A table is refused when its format differs (`stats.table.FORMAT`).
- **Paths:** a work dir's record names paths relative to its tree (`points.json`, read by `record.manifest_path`), or portable (`paths.portable`); the registry, the machine's, names absolute ones.
- **Times:** ISO 8601 in UTC, to the second, in a record (`record.now`); epoch seconds in a live stream or a registry entry (`t`); local time in a file's name (`log/<t>.jsonl`). One helper each way, `fileio.iso(t)` and `fileio.epoch(text)`, an ISO time without a zone read as UTC; `record.now`, `plotdoc`'s `written` and the attempts' times shown (`house_status._local`) go through them. A day (`workdirs.toml`'s `recognised`, a setup's `date`) is a date, not a time.
- **Writers:** `fileio` writes and reads them (above); `shellrc` and `record_snapshot`'s staged folder keep their own.
- **Ownership:** a point's outcome is told in five places, each with one question: `.complete` and `identity.json` (is it done, for which inputs; the last success), `provenance.json` (how the last success was made), `attempts.jsonl` (each try), `run.jsonl` (what the run did, in order; `log.runs` runs), `points.json`'s `state` and `cause` (its state now, for a reader that should not need the layout; rewritten each run).
- **Costs:** about 40 kB in 15 files of records and logs a point (`record.RECORD_BYTES`, `RECORD_FILES`), and the journal's 204 B a line (`record.JOURNAL_LINE`), as `--plan` says above; the run log keeps a tool's progress and running σ once a minute (doc:live-event-volume).

## No longer holds

- `status.jsonl` appends run after run.
- `points.json` names absolute paths.

## Decisions

- **V467** `status.jsonl` holds one run, as `run.jsonl` does (I-184): the runs before it are in `log/` beside it, named `status-<t>.jsonl`, cut by `[run] log.runs`.

- **V466** `fileio` is the one writer and reader of records, at rank 0 with nothing of the runner imported, so every rank may use it.

- **Off the plan** (round 21's implementer, awaiting the developer's yes): `shellrc` keeps its own writer, since `recipes/build_stack.py` loads it by its path and it can import nothing of the package; a tool's own status line is passed on unchecked (`events.foreign`); `house_status._local` reads an ISO time without a zone as UTC, not local (a record always carries its zone).

- **V465** `points.json` names `products`, `results` and `output` relative to the Run's folder in its own tree, and every record file is format 3 (gates A, B); `roots` keeps the absolute folders for post tools, which Heimdall never reads (gate J).

## Stable pages need

- `outputs`: `mark`, not `tag`, and the layout's `folder`.
- `events`: `KINDS`, the one encoder, `status.jsonl` a run, what the run log and the hub keep.
- `live-runs`: `configuration_folders`, the one-writer rule, the queue lock a user.
- `runner`: `fileio.py`'s row is in its rank table already (the developer's order, 2026-11-30); its jobs as above.

- `provenance`: format 3; `points.json`'s `folder`, `roots`, relative paths and portable `config_file`; `mark`'s format, `record.FORMAT`; the rules above.
- `paths` (guide): `{points}`'s contract, paths relative to `roots`.
