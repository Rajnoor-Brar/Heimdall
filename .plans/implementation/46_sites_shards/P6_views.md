# P6 · Views: merged points, shards, submissions (design 22 P5, design 19 P2's views)

**P6.1 Merged points drawn** (M).
- `plot_points`, sets and figures address merged points by their names.
- Under `stack`, a legend's and a table's count says "N events per component".
- Stats read merged points as points.
- Check: `python -m pytest -q tests/runner/test_shards_views.py -k merged`; `tests/integration/test_plot_stage.py`.

**P6.2 `<point>/<shard>`** (S): one shard's product in a set or a figure; on a fetched Run, `hpc:A/E/R` then `<point>/<shard>` (decision log).
- Check: `python -m pytest -q tests/runner/test_shards_views.py -k shard_curve`.

**P6.3 Old Runs, migration, docs** (S).
- An old Run's `<cfg>/<group>/` is still drawn, marked as an old combined group. A rerun makes merged points from the library's replica entries.
- The errand-file page says `suffix`'s three forms (gate 1 item 12).
- `guide/scale.md` and the Sherpa page: live-doc lines only. The stable pages change at crystallising.
- Check: `python -m pytest -q tests/runner/test_shards_views.py -k old tests/runner/test_docs.py`.

**P6.4 Counts in `status` and `runs`** (S). Shards are counted within points: `12 points (48 shards): 30 shards done`.
- Check: `python -m pytest -q tests/runner/test_runs.py tests/runner/test_status.py` (or the file `git grep -l "def test.*status" tests/runner` names first).

**P6.5 A submission in the usual views** (M). [19 P2](../../design_plans/19_cluster/P2_run_with_slurm.md) § In the usual views:
- the submission is one registry entry of kind `slurm`;
- `runs` takes its state from one `squeue`/`sacct` call for every listed submission (S3: one parser), and its counts from the markers;
- `status` and `-w` read the markers;
- `log` shows a worker's log;
- `runs -s` scancels;
- a verdict is written by the finish job (C4);
- a login-node note when a local run would run heavy work there (A5).
- Check: `python -m pytest -q tests/runner/test_runs.py tests/runner/test_live.py tests/integration/test_cluster_emulated.py`.

Blocked by: P5. Log:
