---
id: live-shards-views
summary: design 22 P5 as built: merged points and their shards drawn, a set's <point>/<shard>, an old Run's combined groups, shards counted in status and runs
affects: plots-sets, scale, errand-file
code: framework/runner/plot_data.py, framework/runner/plotdoc.py, framework/runner/plot_pages.py, framework/runner/sweep_sets.py, framework/runner/plot_checks.py, framework/runner/house_status.py, framework/runner/runs_recorder.py, framework/runner/record_snapshot.py
issue: none
---

# Merged points in the views (live)

How a point of shards ([shards](shards.md)) is drawn and counted (round 46 P6, design 22 P5).

## Now holds

- **A merged point is drawn as a point** (round 46 P6.1, design 22 P5). `plot_data.recorded` reads a sharded Run's manifest, which names merged points, as its points, each with its shards (`Member.shards`, a shard's YODA under its point's `shards/<tag>/`, drawn when its marker is). The plot document keeps a member's shards inline (`[members.<point>] shards = { <tag> = {…} }`) and the configuration's stacked quantities (`[axes] stacked`); `@events` says `N events per component` for a Run whose configuration stacks. Stats read merged points as points.
- **`<point>/<shard>` names one shard** (round 46 P6.2): a set's or a figure's selector with a `/` chooses among the shards (`A/s1`, `A/*`), and one without never does (`sweep_sets.chosen_points`); a shard's curve says its combined values (`plot_pages._shard_said`). Checked at plan time against the configuration's shards (`plot_checks._shards`). `SHARDS`, the folder's name, is owned by `sweep.py` (rank 1), so a set can name it.
- **An old Run's combined groups** (V35: a manifest naming the sweep's points, a group's `.complete` beside them) are read as before, each group a point of stage `combined` (round 46 P6.3).
- **Counts** (round 46 P6.4): `heimdall status` says `; N points (S shards): D shards done` after its counts (`house_status.shards_said`); a run's registry entry keeps `shards_completed` and `shards_total` beside its points' (`runs_recorder`: a shard's end is not a point's), and `heimdall runs` shows `k/n (d/s shards)`.
- **A sharded Run's snapshot holds its shards' cards** (round 46, found by P8.2 on `hpc`). A merged point plans only its merges; its shards plan the tools. `record_snapshot.snapshot_files` and `write_given`'s base cards read the shards too (`with_shards`), so the snapshot holds the base cards (`Demo/ep.cmnd`) and `<tag>.base.<ext>`. Before, a Slurm worker re-planning from the snapshot alone stopped with `base config not found`.

## Stable pages need

- `scale`, `errand-file`, `plots`, `Sherpa`'s page: a merged point drawn as a point, `<point>/<shard>` in a set, `[errand] suffix`'s three forms (gate 1 item 12), `status`'s and `runs`' shard counts (round 46 P6).
