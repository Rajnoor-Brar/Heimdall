---
id: live-overhaul-records
summary: a Run's folder, logs, events and records after the overhaul, and which settings of theirs nothing reads
affects: events, provenance, outputs, housekeeping, data-model, identity, run-tree, model, plot-stage, validation
---

# A Run's folder and records, after the overhaul

## Now holds

```
records/<A>/<E>/<R>/
  configs/                 what the Run was given: the errand file, its imports and cards, .presets/, snapshot.toml,
                           baseline.toml, and <point>/point.toml with its final cards
  points.json              every point's values, products, folders, identity, seed and state
  points/<point>/          one folder a point: cards/, config/, commands.sh, context.toml, provenance.json,
                           identity.json, merge.json, .complete; a merged point's shards in shards/<tag>/
  live/                    work.db (tasks, tries, staff, asks), kept; endpoint, *.state, asks/ while a launch goes
  logs/attempts.jsonl      each launch's begin, submitted and end lines
  logs/<NNN>/              a launch's logs: staff/, points/<point>/[<shard>/]<tool>.<try>.avro, stages/, state/, asks.<seq>/
  logs/plot/               a drawing's failures
  logs/000-imported/       what a rewritten Heimdall 2 Run kept (overhaul-old-runs)
  run/                     on Slurm: the scripts, slurm.json, keys/ (secret, never sent anywhere)
  mark                     its mark and labels
```

`results/`, `reports/` and `.cache/` are as [outputs](../stable/guide/outputs.md) says, and so are the points library, its links and its commands.

- **A finished point keeps** `cards/`, `config/`, `commands.sh`, `context.toml` and its records in `points/<point>/`; the rest of the folder goes unless `--keep work`. A failed one keeps everything. Deleting `logs/` reruns nothing; deleting `points/` does.
- **Tries** are `work.db`'s: each task's every try, its verdict, cause, the tool blamed, host and times. `status`, `show` and `log` read them there.
- **Logs are records, not text:** each tool and each member of the staff writes one Avro file, a record a line said, with its criticality (Info to Crash), code and sentence (`framework/schemas/logs.toml`). `heimdall log` and `runs -l` print them. `--log-intensity` says how much is kept, `--packaging` how ([overhaul](overhaul.md)).
- **What a tool says** reaches the staff as before: `HEIMDALL_STATUS_FD`, or its folder's `filters.toml`, whose rules and `emit` words stand. Progress is state, never a log record.
- **Costs:** about 15 kB in 12 files a point for its folder and its `configs/` (`record.RECORD_BYTES`, `RECORD_FILES`, measured on a Pythia → Rivet point). `--plan` says it.
- **`--keep logs`** is `--log-intensity verbose` at least, `--keep journal` is `traces`.
- **Writers** use `core/primitives/fileio.py` as [provenance](../stable/internals/provenance.md) § The rules says. `work.db` has one writer, the overseer, on a node-local copy it publishes.
- **C11** names each quantity's chosen value indices, values and the repeated tag when points would share a directory; clashes of joined tags show at most three names and the count of the rest.

## No longer holds

- `config/` as the snapshot's name, `logs/<point>/` as a point's working folder, `history/<n>/`, `<tool>.log` digests, `live.json`, `launches/`, `status.jsonl`, `run.jsonl`, `log/`, and a point's `attempts.jsonl`.
- **The event bus** and its listeners: `events.py`, the `Hub`, `Journal`, `RunLog`, `Recorder`, the watch socket, compaction. A drawing's steps (`plots/progress.py`) reach the staff through the status pipe.
- **`[run] log`'s keys:** `head` and `tail` still size a drawing's failure log. `digests`, `full`, `worker_every`, `runs` and `compact` are accepted and read by nothing: every launch's logs are kept.
- `parallelism`, in a configuration and in `points.json`'s constants ([overhaul-old-runs](overhaul-old-runs.md)).

## Stable pages need

- `events`: rewritten whole but for § `filters.toml` and the status channels. `provenance`: its paths, the attempts line, § Costs, § Ownership's list.
- `outputs`: the `records/` tree, § What a run keeps, the `journal` word. `run-tree`: rewritten from the tree above. `housekeeping`, `identity`, `plot-stage`, `model`: `configs/` for `config/`.
- `data-model`: the rows of `events`, `watch`, `execute`, `configure` and `runs` go; `Task`, `Staff` rows, `RunView` and `Stream` come. `Configuration` has no `parallelism`.
- `validation`: C11's words, above.
