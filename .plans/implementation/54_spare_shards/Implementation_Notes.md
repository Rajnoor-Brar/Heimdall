# Round 54 · Implementation notes

Each decision made off the plan: date, step, why, where.

- **2026-12-08 · P2 · `merged_for` filters the merge's argv and its points interface.** A merge's argv names its
  inputs as paths, or as `name=path` (`tools_argv`'s `inputs` and `named_inputs`); both forms of a dropped shard are
  taken out, and its interface keeps only the used shards. A handler that wrote its inputs into a config file would
  not be filtered; rivet-merge and hadd take theirs on the command line. Where: `framework/runner/quorum.py`.
- **2026-12-08 · P2 · the merged events count only the quorum's shards** (`tools._merged`'s `total`), so a point's
  `events` stays the configuration's.
- **2026-12-08 · P2 · `quorum.py` is the round's module, rank 3,** beside execute (which is at 794 of 800 lines). Its
  rank is in `runner/__init__.py`; the runner page (stable) is listed under the live doc's "Stable pages need".
- **2026-12-08 · P3 · a spare's attempt is verdict `stopped`, cause `spare`** (as `requeued` is, V484): blame,
  `_finished` and `run_points` treat it as neither failed nor a stop of the run. The merge itself runs under the run's
  stopper, not the shard's own, so a spare flag can never stop a merge.
- **2026-12-08 · P3 · a run with N shards complete and the point unmerged merges it and runs no more shards**
  (`quorum.settled`), so a later run never runs spares for nothing.
- **2026-12-08 · P4 · a submission runs no spare of a point already merged** (`cluster.submit`'s units), and records
  `spares` (their names) for the progress line.
- **2026-12-08 · P5 · the local runs listing (`heimdall runs` of a run on this machine) counts every shard, spares
  among them** (the recorder counts shards ended); `heimdall status` and a Slurm submission's progress say the spares
  apart. Taking them apart in the recorder needs a field through runs.py and stages.py; left.
- **2026-12-08 · P5 · the "method record" of a curve is the page document's member entry:** `merged_shards` there
  (plotdoc), read from provenance.json. The stats method records (`rankcmd`, `statstable`) hold no points' shards.
- **2026-12-08 · P4 · the finish job's sweep (`merge_left`) has no test of its own with spares:** it calls
  `merge_ready`, whose quorum P3's tests exercise through a real run.
- **2026-12-08 · P2 · a contradiction, resolved by the test:** stable docs are edited only when ordered, yet
  `test_docs::test_the_rank_table_is_the_runners` requires every module in runner.md's rank table. Only that row
  changed (`quorum.py` added to rank 3's file list); its description stays for the crystallise.
