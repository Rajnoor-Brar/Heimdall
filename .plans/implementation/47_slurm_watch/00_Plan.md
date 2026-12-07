# Round 47 · Watching a Slurm submission

Source: design plan [24](../../design_plans/24_slurm_watch/00_Plan.md), approved and ordered built 2026-12-07.

## The gate (2026-12-07, the developer)

1. A worker's event record: `cluster/<stamp>/events/<label>-<job>[_<task>].jsonl`, beside its Slurm log, never moved or
   cut; the finish job keeps the Run's `run.jsonl`; `heimdall log` reads the workers' files with it.
2. `heimdall runs -w` on a submission: a header of totals (Slurm states; points, shards, events; rate; ETA) and the
   usual live line a running shard.
3. A dry run that makes a new Run marks it dry; the next real configure of that configuration takes it back.
4. `heimdall run` starts or carries out a run, nothing else: `--status`, `--cancel`, `--probe`, `--probe-wait`, `--sync`
   removed outright → `heimdall runs JOB|<A>/<E>/<R>`, `heimdall runs -s JOB`, `heimdall sites [SITE] --probe`,
   `heimdall runs --sync JOB|<A>/<E>/<R>`.

Assumptions standing: worker files on the shared filesystem only; the watch reads files and runs `squeue` once a
minute, never submits or cancels; the run log's progress pace (a line a tool a minute) stays; a shard still integrating
shows "integrating" and is left out of the rate; `heimdall runs` (the listing) reads markers only, the events only in
a submission's block and in `-w`.

Implementation autonomy: the developer ordered "execute it right away": decisions off the plan are made alone and
logged in Implementation_Notes.md.

## Found while planning

- The sync job runs `heimdall run <Run> --with slurm --sync` (`cluster.py:491`): it becomes `heimdall runs --sync <Run>`.
- `heimdall runs -s JOB` already scancels a submission (`cli_runs.stop_named`).
- A worker's `RunLog` is compacted at its end (`[log] compact`): its progress lines go. A worker's file keeps them.
- The registry entry's `submission` is set from `jobs.toml`; a Run's latest submission is `cluster.submissions_of(run)[-1]`.
- Hints naming the old flags: `cluster.py:410,552`, `session_plan.py:174`, `session_jobs.py:47`, `cli_runs.py:338,392`,
  `house_status.py:375`, `site.py:12,18`, `cluster_probe.py:1,283,347`, `schema/run.toml:1983`.

## Execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P0 | `run` keeps to running | `tests/runner/test_cluster.py test_sync.py test_cluster_probe.py test_image.py test_one_cli.py test_flags.py` pass | — | M |
| P1 | a worker's own record | the new test in `test_cluster.py` | P0 | S |
| P2 | a submission's progress | the new tests in `test_cluster.py` | P1 | M |
| P3 | `runs -w` on a submission | the new test in `test_cluster.py`; by hand on hpc | P2 | M |
| P4 | `heimdall log` finds a worker's point | the new test in `test_runlog.py` | P1 | S |
| P5 | dry runs keep no serial | the new test in `test_cluster.py` | — | S |
| P6 | suites, hpc, report | fast and slow suites; hpc pulled (asked) | P0–P5 | S |

## How a step is done

A test failing on the old code first; the change; its live doc (`docs/live/sites.md`, `docs/reference/` regenerated
by `make docs` where the parser changed) in the same commit; the named check; a Progress line here.

**Stop rule:** a check failing outside the step's scope goes to Implementation_Issues.md with its output, the step is
marked `blocked` if it cannot pass, and the work goes on.

## Always / Never

- Stage by path, one concern a commit; never push unasked; `taskset -c 0-5 nice -n 10`; one pytest session at a time.
- Never touch hpc's checkout but by `git pull --ff-only`, and only once asked to push.
- The developer's running submission on hpc stays as it is.

## Progress

- 2026-12-07: planned.
- 2026-12-07: P0 done (1096 passed in its check).
- 2026-12-07: P1 done (910 passed in its check).
- 2026-12-07: P2 done (75 in its check; docs, sizes, runs 939).
- 2026-12-07: P3 done.
- 2026-12-07: P4 done (re-aimed at the Run's log; Implementation_Notes).
- 2026-12-07: P5 done (124 passed in its check).
- 2026-12-07: P6 fast suite at e1579ce: 8 failed, 4745 passed, 6 skipped. 7 carried (palettes ×4, mpl twelve colours,
  plot line styles, integration runs drawn together). 1 a shared-scratch collision (P6 Log). Slow suite held: another
  session is running pytest.
- 2026-12-07: P6 slow suite, run in round 48 at 36c8c3b: 170 passed, 0 failed. hpc's pull waits for its running submission (round 48's plan).
