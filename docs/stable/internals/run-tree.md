---
id: run-tree
summary: a Run's folder: configs, points, live, logs, run; who writes each file and when; what may be deleted
code: framework/core/tools/record.py, framework/core/tools/record_snapshot.py, framework/core/execution/initiator.py, framework/core/logging/state.py, framework/core/primitives/home.py, framework/utilities/rewrite/records_v3.py
---

# A Run's folder

```
records/<A>/<E>/<R>/
  configs/                 what the Run was given
    <errand>.toml, cards, imports, .presets/, snapshot.toml, baseline.toml
    <point>/point.toml     its values, identity, seed, and its final cards beside it
  points.json              every point: values, products, folders, identity, seed, state
  points/<point>/          the point's own folder, or a link into the points library
    cards/ config/ commands.sh context.toml provenance.json identity.json .complete
    merge.json shards/<tag>/                 a merged point's
  live/                    work.db, kept; and while a launch goes:
    endpoint overseer.lock overseer.state foremen/<who>.state asks/
  logs/attempts.jsonl      each launch's begin, submitted and end lines
  logs/<NNN>/              one launch
    staff/<who>.<seq>.avro overseer.std
    points/<point>/[<shard>/]<tool>.<fence>.avro   and .log, a failure's last lines
    stages/<stage>/ state/ asks.<seq>/
  logs/plot/               a drawing's failures
  logs/000-imported/       what a rewritten Heimdall 2 Run kept
  run/                     on Slurm: the scripts, slurm.json, keys/
  mark                     its mark and labels
```

`results/<A>/<E>/<R>/` holds the products and pages: [outputs](../guide/outputs.md).

## Who writes what

| File | Writer | When |
|---|---|---|
| `configs/` | the initiator, staged in `configs.new/` | at each launch that changes it |
| `live/work.db` | the initiator, then the overseer alone | every `[runs] publish_every`, whole, and at the end |
| `live/*.state` | the overseer; each foreman its own | when changed, at most every `state_every` |
| `live/asks/*.ask` | whoever asks | [run-control](run-control.md) |
| `logs/attempts.jsonl` | the initiator and the overseer, a line appended whole | at a launch's begin, submission and end |
| `points/<point>/` | the worker that runs it, under its lock | `.complete` last, after the overseer's word |
| `points.json` | the overseer | once the points are through, and at the end |
| `logs/…avro` | one writer a file | [events](events.md) |

Every file is written whole and renamed in, or appended a whole line: [provenance](provenance.md).

## What may go

- **`points/<point>/` is the record.** Deleting it reruns the point. A finished point's working files go by themselves unless `--keep work`; a failed one keeps everything.
- **`logs/` holds a Run's account.** Deleting it reruns nothing; without `logs/attempts.jsonl` the Run is no longer listed.
- **`live/work.db`** holds every try. Without it the points on disk still count, their tries are forgotten, and the next launch makes a new one.
- **`run/keys/`** is secret. It, `live/` but `work.db`, and the logs but `attempts.jsonl` never leave the machine by `sync`, `retrieve` or `unify` (`home.stays_home`); `retrieve --logs` fetches the logs.

## A Heimdall 2 Run

One with `config/` and no `configs/` is refused by every reader, naming the command that rewrites it, `framework/utilities/rewrite/records_v3.py <work dir>`: once a work dir, by hand, with `--dry-run` first. Each point's identity is checked before anything moves; what has no place any more goes to `logs/000-imported/`, read by `heimdall log <AER> --old`; its tries go into a `work.db` as launch 0. Nothing is deleted, and the library is not touched.
