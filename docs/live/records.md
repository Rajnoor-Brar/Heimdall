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

- **What a stream keeps** of a point's σ, messages and heartbeats: doc:live-event-volume.

## No longer holds

## Decisions

## Stable pages need
