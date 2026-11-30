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
- **A newer stream is said to be newer:** `watch` (live, and `--file`) and `heimdall log` show an event of a newer Heimdall's stream (its `v` above `events.VERSION`) as far as they understand it, saying `(a newer Heimdall's stream: shown as far as it is understood)` once, before the first (`watch.show`).
- **What a stream keeps** of a point's σ, messages and heartbeats: doc:live-event-volume.

## No longer holds

- `points.json` names absolute paths.

## Decisions

- **V465** `points.json` names `products`, `results` and `output` relative to the Run's folder in its own tree, and every record file is format 3 (gates A, B); `roots` keeps the absolute folders for post tools, which Heimdall never reads (gate J).

## Stable pages need

- `provenance`: format 3; `points.json`'s `folder`, `roots`, relative paths and portable `config_file`.
- `paths` (guide): `{points}`'s contract, paths relative to `roots`.
