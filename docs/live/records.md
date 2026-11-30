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

- **`--plan` states what the run will write** (`session_plan.writes_line`), after its count line: `records and logs: about <size> in <files> files`, from `record.RECORD_BYTES` (40,000) and `RECORD_FILES` (15) a point, measured on a Pythia → Rivet point (audit 07 §2; `tests/integration/test_record_volume.py` holds them within a factor of two). With `logs` kept it adds `, and each tool's whole output`; with `journal`, `; the journal: about <size> for a Pythia chain`, points × events ÷ 100 ÷ threads × `record.JOURNAL_LINE` (204 B). Nothing is refused. `--journal`'s help and `KEEP_WORDS["journal"]` state its rate: about 2 MB a point per million events at one thread.
- **What a stream keeps** of a point's σ, messages and heartbeats: doc:live-event-volume.

## No longer holds

## Decisions

## Stable pages need
