# Round 36: implementation notes

Each decision made off the plan, with its date, step, why and where.

| Date | Step | Decision | Why | Where |
|---|---|---|---|---|
| 2026-12-01 | P1.1 | A shed point's end is its own point event, `state: "requeued"`, and its attempt `verdict: stopped, cause: requeued` | the views, the recorder and the journal tell a requeue from a user's stop without reading the message; it is neither ended nor running | `execute._finished`, `execute.blame`, `record.cause_text`; `events`, `runs_recorder`, `watch_reducer` |
| 2026-12-01 | P1.1 | `PointStop.__setattr__` forwards every field but `run`, `shed` and `states` to the run's `Stopper` | `run_group` and the ladder set `hard` and `requested` on the stopper they hold; a point's copy would hide a user's second Ctrl-C from the run | `stopping.PointStop` |
| 2026-12-01 | P1 (fast suite) | `Stopper` and `PointStop` moved out of `execute.py` into a new rank-0 `stopping.py`, with a row in doc:runner's rank table | `execute.py` went over 800 lines (`test_sizes`); the rank-table test requires the row, so `docs/stable/internals/runner.md` changed (as `fileio`'s did, 8fa3a62) | `stopping.py`, `RANKS`, runner.md |
| 2026-12-01 | P2 (fast suite) | `clean_selection`, `Chain` and `GOING` live in `house_clean`; `runs._own` and `runs._chain_keys` became public (`owned`, `chain_keys`) | `runs.py` went over 800 lines; `house_clean` already owns `heimdall clean` | `house_clean.py`, `runs.py`, `complete.py` |
| 2026-12-01 | P3.1 | `grand()`, `grand_slots`, `set_grand_slots` and `grand_file` live in `jobqueue`, not `runs` | the same size cut; every caller is rank 3 or above | `jobqueue.py` |
| 2026-12-01 | P3.4 | `--resume-queue` hands a lost member its place by `HEIMDALL_GRAND_PLACE`, read once by `wait_slot` | the relaunch is a fresh command line; an env var keeps `joined` out of the user's argv and out of `again` | `cli_runs.relaunch_entry`, `jobqueue.wait_slot` |
| 2026-12-01 | P3.2 | `run --queue` is not a `[heimdall]` preference: a mode of one run (`NOT_PREFERENCES`) | a file's `queue = true` beside a command line's `--queued-to` would be refused as two queues, a refusal the user did not type | `cli_parse.NOT_PREFERENCES` |
| 2026-12-01 | P3.3 | `--merge` added to `test_imports`' contract words | `merge` is a tool folder's name; the option names no tool | `tests/runner/test_imports.py` |
