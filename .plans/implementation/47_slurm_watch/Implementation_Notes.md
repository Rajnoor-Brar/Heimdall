# Round 47 · Implementation notes

Decisions made off the plan, each with its date, step, why and where.

- **2026-12-07 · P0 · `heimdall utils sites --probe`, not `heimdall sites --probe`.** `sites` is a command of the
  `utils` group (`groups.GROUPS`); a bare `heimdall sites` is refused with "did you mean 'heimdall utils sites'". The
  gate's form named the command, not its group. Where: `cli_house.cmd_sites`, `docs/live/sites.md`.
- **2026-12-07 · P0 · No errand form for a submission.** `run P/c --status` found each configuration's latest submission
  from the errand file, even after an edit (V510). `heimdall runs` takes a JOB or a Run (the gate); an errand file is
  neither, so that form went with the flag, and its two tests (`test_finding_an_errand_that_no_longer_loads_names_the_run`,
  the errand half of `test_finding_none_says_no_submission`) with it. A Run is found by path, which an edit never moves.
- **2026-12-07 · P0 · `[heimdall.run] cancel` in `test_flags`' table became `force`.** `run` has no `cancel` any more,
  so the row tested an unknown option; `force` is another mode `run` keeps.
- **2026-12-07 · P0 · `cluster_watch.py` named in the stable rank table's CLI row** (the user allowed the one entry).
  `runner.md` sat at 11,999 bytes of its 12,000 cap, so a row of its own did not fit: the module joins the row of the
  `cli_*` modules it was cut from, and that row's `HANDLERS` gloss is shortened to make room. Nothing else changed there.
- **2026-12-07 · P4 · Re-aimed from a point's log to the Run's.** The plan said `heimdall log <Run>/<point>` should find
  a point's account in the workers' files. Read before building: `house_status.point_log` reads the point's own record
  (`attempts.jsonl`, `logs/<point>/`), never the run log, so a point's log was whole all along. What P1 did change is
  the Run's log, `heimdall log <Run>`, which became the finish job's alone: P4 prints the workers' files there.
- **2026-12-07 · P6 · Four of the fast suite's failures were this round's, fixed in one commit.** `submission_of` moved
  from `cluster_watch` to `session_jobs`: `cluster_watch` is read by `house_status`, which `session_jobs` reads, so its
  import of `session_jobs` closed a cycle (test_imports counts function-level imports too). `cli_runs` had no room
  under its 800-line cap. `submission_named` passes a two-part ref such as `Demo/jets` to `run_ref`, which refuses it in
  its own words; only a three-part ref or a path is refused as "no Run". The live doc lost an old command's spelling;
  test_site stopped reading flags `run` no longer has.
- **2026-12-07 · P6 · A shared-scratch collision, not a defect.** A run of the targeted tests hung for twelve minutes,
  and then `test_stop_runs_s_scancels_a_submission` failed three times in a row, also on HEAD's runner: the registry entry
  the test wrote vanished between two subprocesses. Probes in the test showed `forge/scratch/runs` emptied from outside
  the process. With no other pytest left on the machine it passed twice running. The likeliest cause is another
  session's pytest sharing `forge/scratch` (invariants: one pytest session at a time).
