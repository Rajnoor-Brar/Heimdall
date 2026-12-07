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

## No longer holds

- Every job of a submission writing the Run's `run.jsonl`: workers started together moved each other's live file into `log/`, and past `[log] runs - 1` deleted it (an open handle writing on into an unlinked file); the finish job's then took its place. Where `live-sites` says `HEIMDALL_SLURM_WORKER=1`, or `$HEIMDALL_SUBMISSION` exported in the finish job's script alone, read the label and both (P1).
- `heimdall run`'s `--status`, `--cancel`, `--sync`, `--probe` and `--probe-wait`: removed outright, an argparse error. Their errand form (each configuration's latest submission found from an errand file, V510) went with them: a submission is named by its job or its Run. Where `live-sites`, `live-cluster-hpc`, `live-cluster-hpc-proven` and `live-sync` say `--status`, `--cancel`, `--sync` or `--probe` (or `cli._cluster_record`), read `heimdall runs <A>/<E>/<R>`, `heimdall runs -s`, `heimdall runs --sync` and `heimdall utils sites --probe`.

## Decisions

- **V587** `heimdall run` starts or carries out a run, nothing else (the user, 2026-12-07): a submission's state, its cancelling and its sync are `heimdall runs`' (a JOB, or a Run for its latest submission), the Slurm probe `heimdall utils sites --probe` (here, or a site's twin over ssh). The old flags are removed outright, not refused with a pointer (the user's choice). Gave up: finding a submission from its errand file; a submission is named by its job or its Run.
- **V588** A Slurm worker keeps its events in a file of its own beside its Slurm log, and the Run's `run.jsonl` is the finish job's: one file a Run cannot hold the accounts of jobs that run at once without a lock across nodes, and a file a job is what a watch follows and what `heimdall log` reads (design 24, the user's choice of three). Gave up: one `run.jsonl` holding a submission's whole account.

## Stable pages need

- `scale` § cluster, `everyday`, `setup/cluster`: a submission's state, cancel and sync by `heimdall runs`, the probe by `heimdall utils sites --probe` (V587).
