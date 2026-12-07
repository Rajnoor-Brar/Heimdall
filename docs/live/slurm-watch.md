---
id: live-slurm-watch
summary: round 47 (design 24) as built: heimdall run keeps to running; a Slurm submission looked at, cancelled and synced by heimdall runs, a site probed by heimdall utils sites --probe
affects: scale, everyday, cluster, settings-cluster
code: framework/runner/cluster_watch.py, framework/runner/events.py, framework/runner/session.py, framework/runner/cli_runs.py, framework/runner/cli_house.py, framework/runner/cluster.py, framework/runner/cli_parse.py
issue: none
---

# Watching a Slurm submission (live)

Round 47, design 24: what a login node shows of a submission while its jobs run, and which command shows it.

## Now holds

- **`heimdall run` starts or carries out a run, nothing else** (P0, V587). A submission is looked at, cancelled and sent by `heimdall runs`, a site probed by `heimdall utils sites`:
  - `heimdall runs JOB` (or `-i JOB`) on a submission prints its block, then its state (`cluster.status`: each point, each job and worker task, `live-sites`). `heimdall runs <A>/<E>/<R>` (or a path into a Run) names the Run's latest submission (`cluster_watch.submission_named`): its block when this machine's registry holds it, else its state alone. A Run that does not exist, or has no submission, is refused.
  - `heimdall runs -s JOB|<A>/<E>/<R>` scancels a submission's jobs (`cluster.cancel`).
  - `heimdall runs --sync JOB|<A>/<E>/<R>` sends its Run to its clients (`site.sync`, `live-sync`); the sync job runs this form.
  - `heimdall utils sites --probe [--probe-wait MIN]` probes this login node's Slurm (`cluster_probe.probe`, 15 minutes' wait by default); `heimdall utils sites SITE --probe` runs it in SITE's twin over ssh (`site.twin_command`). `--probe-wait` alone is refused.
  - Hints that named the old forms name these: a second submission's refusal, a `--here` run beside a live one, the submission's last line (`heimdall runs <A>/<E>/<R>: where they are`), its row in `heimdall runs`.
- **A worker's own events** (P1, V588). A worker's script exports its label, `HEIMDALL_SLURM_WORKER=workers-8` (once `=1`), and its submission, `HEIMDALL_SUBMISSION`. Its run log is `<submission>/events/<label>-<job>_<task>.jsonl` (`cluster_watch.worker_log`; `<label>-<job>` outside an array, `-pid<N>` outside Slurm), beside its Slurm log `logs/<label>-<job>_<task>.log`: never moved into `log/`, never cut by `[log] runs`, never compacted, so a tool's progress (a line a minute) stays in it. The Run's `run.jsonl` is the finish job's (and a direct run's) alone. Only the finish job ends the registry entry: `cluster.ended` passes over a worker.
- **A submission's progress** (P2, `cluster_watch.progress`), from the record alone (no plan, no Slurm). A submission records its units in `jobs.toml`, `units = { "<point>" | "<point>/shards/<tag>" = <events> }` (`cluster.submit`, every unit of the Run). Points complete by their markers against `point.toml` (`cluster.counts`); a shard by its marker, `points/<point>/shards/<tag>/.complete` (configuration records no shard's identity, so any marker counts), a whole point's events only when its marker holds its identity. Events done: a complete unit's whole, a running unit's latest count; the rate: the running units' latest rates together; the ETA: the events left at that rate. A unit is running from its `point started` in a worker's file until its end there; with no count yet it shows its phase (`integrating`), or `starting`. A submission written before P2 has no units: its points alone.
  - `heimdall runs JOB|<A>/<E>/<R>` prints, under its state, `progress: 0/4 points · 23/64 shards · 3.10M/40.0M events · 85/s · ETA 09:12:00 · 2 integrating`, then a line a running unit: its worker (`workers-8-301_3`), the unit, its count and rate or its phase.
  - `heimdall runs`' listing shows a submission's shards beside its points, `on Slurm · 0/4 (23/64 shards)`, from markers alone: it reads no event file, so a listing of many submissions stays quick.
- **`heimdall runs -w JOB|<A>/<E>/<R>` on a submission** (P3, `cluster_watch.follow_submission`; `heimdall watch` the same), on its login node or any machine sharing its file system. It reads every worker's file, `events/*.jsonl` (a file begun while it follows too), into the usual view (live on a terminal, plain otherwise): each worker's events tagged with its file's name as their run, so the view keeps the workers apart and names each block's worker; only the first worker's title is said. A line every minute: Slurm's word for its jobs (`Slurm: 8 RUNNING, 2 PENDING`, from sacct under squeue) and the progress (P2). It leaves when the finish job has ended the entry, with `ended: <verdict> · progress: …`; a Run this machine's registry does not hold leaves when Slurm has no job of it left (where Slurm is not, only Ctrl-C leaves). Ctrl-C leaves the jobs running. It never submits or cancels.
- **`heimdall log <A>/<E>/<R>` of a Run with a submission** (P4, `cli_house._workers_logs`) prints its latest submission's workers' files, each under `── <label>-<job>_<task> ──`, then `── run.jsonl ──` (the finish job's); before the finish job has run, the workers' alone, with no refusal. `--run N` reads the Run's `log/` as before, no worker's. A point's log (`heimdall log <Run>/<point>`) was never the run log's: it reads the point's record (attempts, tools' logs), so it needed nothing.
- **A dry run keeps no serial** (P5). `heimdall run --with slurm --plan` of a configuration whose Run does not exist yet writes its scripts into a new Run, as before, and marks it, `<Run>/.dry` (`tools_point.DRY`). A Run holding the mark and nothing real (no `config/`, `points/`, `run.jsonl`, or submission's `jobs.toml`: `tools_point.dry_run`) is no Run to `serials.choose`: no "has no recorded baseline" line, and the next configure of its label takes its number back (said `folder 01: a dry run's, taken back`), its own `config/` written there removing the mark (`record_snapshot.write_given`). Its dry-run script folders stay under `cluster/`, with no `jobs.toml`, so never a submission.

## No longer holds

- A dry run of a new configuration taking a Run number: the real run after it took the next one, and each dry Run said "has no recorded baseline: run it again" (P5).
- Every job of a submission writing the Run's `run.jsonl`: workers started together moved each other's live file into `log/`, and past `[log] runs - 1` deleted it (an open handle writing on into an unlinked file); the finish job's then took its place. Where `live-sites` says `HEIMDALL_SLURM_WORKER=1`, or `$HEIMDALL_SUBMISSION` exported in the finish job's script alone, read the label and both (P1).
- `heimdall run`'s `--status`, `--cancel`, `--sync`, `--probe` and `--probe-wait`: removed outright, an argparse error. Their errand form (each configuration's latest submission found from an errand file, V510) went with them: a submission is named by its job or its Run. Where `live-sites`, `live-cluster-hpc`, `live-cluster-hpc-proven` and `live-sync` say `--status`, `--cancel`, `--sync` or `--probe` (or `cli._cluster_record`), read `heimdall runs <A>/<E>/<R>`, `heimdall runs -s`, `heimdall runs --sync` and `heimdall utils sites --probe`.

## Decisions

- **V587** `heimdall run` starts or carries out a run, nothing else (the user, 2026-12-07): a submission's state, its cancelling and its sync are `heimdall runs`' (a JOB, or a Run for its latest submission), the Slurm probe `heimdall utils sites --probe` (here, or a site's twin over ssh). The old flags are removed outright, not refused with a pointer (the user's choice). Gave up: finding a submission from its errand file; a submission is named by its job or its Run.
- **V588** A Slurm worker keeps its events in a file of its own beside its Slurm log, and the Run's `run.jsonl` is the finish job's: one file a Run cannot hold the accounts of jobs that run at once without a lock across nodes, and a file a job is what a watch follows and what `heimdall log` reads (design 24, the user's choice of three). Gave up: one `run.jsonl` holding a submission's whole account.

## Stable pages need

- `scale` § cluster, `everyday`, `setup/cluster`: a submission's state, cancel and sync by `heimdall runs`, the probe by `heimdall utils sites --probe` (V587).
