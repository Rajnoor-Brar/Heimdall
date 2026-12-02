# P2 `--status` and `--cancel` from the record

Design: [design 19 P1](../../design_plans/19_cluster/P1_hpc.md), item 4. Audit C3, S2.

## Steps

**P2.1 Finding a submission without a plan.** `cluster.submissions(errand, configuration) -> list[Path]`: the folders `records/<A>/<run_folder or name>/*/cluster/*/` holding a `jobs.toml` whose `configuration` is the configuration's key, oldest first by stamp (`latest` is its last). `cluster.submissions_of(run: Path)` the same for one Run's folder. `cmd_cluster` with `--status` or `--cancel` never calls `configure`: a config is loaded and each key resolved by `configmod.for_configuration` only; a Run named as `<A>/<E>/<R>` (or a path into it) is found by `record_snapshot.record_of`, its own submissions read. An errand that no longer loads is refused with the hint `name the Run instead: heimdall cluster <A>/<E>/<R> --status`.
- Check: `python -m pytest -q tests/runner/test_cluster.py -k finding`: a submission found after its errand's baseline changed (a card edited: auto-serial would choose a new Run); found by `<A>/<E>/<R>`; none found says `no submission`.
- Blocked by: —. Log: done 2026-12-02; 4 of its tests fail on the old code.

**P2.2 `--status` from the record.** `status(folder)` takes the submission's folder. A point is `complete` when `points/<name>/.complete` (followed through a library link) holds its `config/<name>/point.toml`'s `library`, else its `identity`. The totals line counts the record's points, not a plan's. The per-job lines, logs and Slurm states as now.
- Check: `python -m pytest -q tests/runner/test_cluster.py -k status`: the existing status test, rewritten to pass a folder; a point whose marker holds another identity is not complete.
- Blocked by: P2.1. Log: done 2026-12-02.

**P2.3 `--cancel` from the record.** `cancel(folder)` as now, from the folder; its registry entry found by `submission`.
- Check: `python -m pytest -q tests/runner/test_cluster.py -k cancel`: cancels after the errand was edited.
- Blocked by: P2.1. Log: done 2026-12-02.
