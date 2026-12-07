# 24 · Watching a Slurm submission: its records, its progress, its live view

Stage 2 (design plan). Gate answered 2026-12-07 (below); approved and ordered built 2026-12-07: round [47](../../implementation/47_slurm_watch/00_Plan.md).

## Context (read from the code, 2026-12-07)

- **Records.** Every job of a submission is an ordinary `heimdall run` (`cluster.script`, `cluster.heimdall_run`), and each one's
  listeners include a `RunLog` on the Run's `run.jsonl` (`session._listeners`, `session.py:431`). A `RunLog` first moves the
  file there into `log/` and cuts `log/` to `[log] runs - 1` = 4 files (`events.kept_before`, `paths.LOG_DEFAULTS`). So
  workers started together move each other's live file away, and past four delete it (an open handle writes on into an
  unlinked file). The finish job does the same last: hpc's Demo `22_p9_sync` keeps the finish job's two lines in
  `run.jsonl`, its worker's account in `log/`. A worker's progress lines also reach its Slurm log
  (`logs/workers-<cpus>-%A_%a.log`, `cluster.py:473`), every `[log] worker_every` = 60 s.
- **Progress.** A submission's registry row counts points by their `.complete` markers (`cluster.counts`,
  `house_status.py:350`): merged points only. A sharded point's shards are library points of their own, each with its
  marker, and are not counted; nor are events. `run --status` lists points and Slurm states (`cluster._states`).
- **Watching.** `heimdall runs -w` attaches to a watch socket of a live process here (`cli_runs.job_at`), and refuses a
  cluster submission; `--file` follows one `run.jsonl` or `status.jsonl` (`watch.follow_file`).
- **Dry runs.** `--with slurm --plan` of a configuration with no recorded baseline configures a new Run, taking its
  serial, and writes its scripts under it (`cluster.submit`, `cluster.py:443`); the next real submission takes the
  serial after. Found on hpc: a real study's work dir got two such Runs before its submission.

## Gate (2026-12-07, the developer)

1. **Records:** per worker, beside its log: `cluster/<stamp>/events/<label>-<job>_<task>.jsonl`, never moved or cut; the
   finish job keeps the Run's `run.jsonl`; `heimdall log` reads the workers' files with it.
2. **Watch view:** a header of totals (Slurm states; points, shards, events done of total; rate; ETA) and the usual live
   line for each running shard.
3. **Dry runs:** a dry run that makes a new Run marks it dry; the next real configure of that configuration takes the
   folder and serial back.
4. Done: the two dry-run Runs in that work dir removed (only their scripts; checked no `jobs.toml`).
5. **`heimdall run` starts or carries out a run, nothing else.** Its `--status`, `--cancel`, `--probe`, `--probe-wait`
   and `--sync` leave it, removed outright (no refusal kept):
   - `--status` → `heimdall runs JOB`: a submission's block, with P2's progress and each Slurm job's state;
   - `--cancel` → `heimdall runs -s JOB`, which already scancels a submission;
   - `--probe`, `--probe-wait` → `heimdall sites --probe`: here on a login node; `heimdall sites SITE --probe` does it
     on that site over ssh;
   - `--sync` → `heimdall runs --sync JOB`; the sync job still pushes on its own after the finish job.
   `heimdall runs` also takes a Run, `<A>/<E>/<R>`, for its latest submission.

Assumptions standing: worker files are written on the shared filesystem only; the watch reads files and runs `squeue`
(one call a minute), never submits or cancels; the run log's progress pace (one line a tool a minute) stays.

## Phases

- **P0 · `run` keeps to running.** The five options removed from `run` (`cli_parse.py:150-162`, `cli.py:176-266`);
  `heimdall runs JOB|<A>/<E>/<R>` shows a submission's block (today's `cluster.status`, later P2's progress);
  `heimdall runs --sync JOB`; `heimdall sites [SITE] --probe [--probe-wait MIN]`. The 41 uses in docs and tests moved
  with them (live docs, `docs/reference/` regenerated). Check: the old flags are argparse errors; each new form gives
  what the old one gave, on the fixtures of `test_cluster.py`, `test_cluster_probe.py`, `test_sync.py`, `test_image.py`.

- **P1 · A worker's own record.** A job with `HEIMDALL_SLURM_WORKER` and `$SLURM_JOB_ID` writes its `RunLog` to
  `events/<label>-<job>[_<task>].jsonl` under its submission (`HEIMDALL_SUBMISSION` exported to workers too), with no
  `kept_before`. Check: a test with two worker runs into one submission keeps both files whole, and `run.jsonl` holds the
  finish job's alone; the old code loses one.
- **P2 · Reading a submission's progress.** One function, `cluster.progress(folder)`: points complete (markers),
  shards complete (their library markers, the Run's `config/` shard list), events done and to do and rate from each
  worker file's latest `progress` per running shard, an ETA from the rate and what is left. Used by the `runs` row and
  `heimdall runs JOB` (each worker task: its node, its shards running). Check: a fixture submission with written worker
  files gives known counts.
- **P3 · `heimdall runs -w` on a submission** (and `runs -w <A>/<E>/<R>`). Follows every `events/*.jsonl` of it (new files picked up as tasks
  start) into one view: the header from P2, `squeue` once a minute, a line a running shard; leaves when the entry has
  ended (the finish job's verdict) or on Ctrl-C. `heimdall watch` the same. Check: a test feeding two files while
  following; a run on hpc against a real submission (by hand, reported).
- **P4 · `heimdall log` of a submission's points.** `heimdall log <A>/<E>/<R>/<point>` finds the point's account in
  the workers' files when `run.jsonl` lacks it. Check: a test.
- **P5 · Dry runs keep no serial.** A dry run that configures a new Run writes a `.dry` mark in it; configure, finding
  the latest Run of the configuration holding only that mark (no points, no `jobs.toml`, no `run.jsonl`), takes it.
  Check: two dry runs then a real one give one Run, serial 01.

Each phase: its live doc (`docs/live/sites.md`) in the same commit, one concern a commit, a test failing on the old code first.

## Not yet specified

- P2's ETA when a shard is still in its integration (no events yet): shown as "integrating" and left out of the rate.
- Whether `heimdall runs` (not `-w`) should read worker files on every listing; if slow on a shared filesystem, the
  markers alone there and events only in `-w` and `--status`.

## Progress

- 2026-12-07: gate answered; leftovers removed on hpc. Second gate: `run` keeps to running (decision 5, P0).
