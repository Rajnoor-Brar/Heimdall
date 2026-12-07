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
