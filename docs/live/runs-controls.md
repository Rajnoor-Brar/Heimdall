---
id: live-runs-controls
summary: heimdall runs JOB, --pause, --queued-to on --resume and --again, and the runs ended in the last 8 hours
affects: runs-listing, run-queue, live-runs
---

# Runs controls

## Now holds

- `heimdall runs JOB` is `heimdall runs -i JOB` (`cli_runs.cmd_runs`), as `heimdall watch JOB` is `runs -w JOB`. Beside a history limit or an action it is refused, naming the flag.
- `heimdall runs --pause JOB` (`cli_runs.pause_run`; `p` at `runs -i` for a running job, the word `pause` typed) sends the worker SIGUSR1 once, as `p` in its view does. A second `--pause` is a force pause (`session_signals.catch_pause`). Refused: what `refuse_unreachable` refuses, a drawing (`NOTHING_TO_RESUME`), a queued or held job (hint `--cancel`), and a job not running. In `runs -i`, `p` is pause for a running job and prioritise for a queued one: the key's meaning follows the state's row of `VERBS`.
- `heimdall runs --resume JOB --queued-to JOB2 [--priority]` and `--again JOB --queued-to JOB2 [--priority]` relaunch into JOB2's queue (`relaunch_entry`'s `after` and `priority`). JOB2 is resolved here to its id (`cli_runs._queue_target`), and the relaunched `heimdall run --queued-to` checks it as any queued run's target. A JOB2 of the relaunched run's own chain is refused: it would wait for itself. `--queued-to` without `--resume` or `--again` is refused, and so is `--priority` without `--queued-to`.
- `heimdall runs` with no option follows the current list with `ended in the last 8 hours` (`house_status.RECENT_HOURS`): the runs that ended within that window, each named by its id, as a history list names them (`runs_listing(recent=…)`, `ended_within`). A pause still in the current list is not repeated there, and neither is a run still going. An empty window prints nothing. When the current list is empty, its one line comes first. `--json` is unchanged.

## Decisions

- **V481** `heimdall runs JOB` is `-i JOB`: a bare listing stays a listing, not a live refresh. Gave up: a self-refreshing `runs`.
- **V482** A relaunch's `--queued-to` is resolved by the command typed, and its id is handed on, so the `[N]` typed names the run seen. Gave up: handing the `[N]` through.

## Stable pages need

- runs-listing: the positional JOB, `--pause` and `p` in the keys' list, the recent section after the current list.
- run-queue: `--queued-to` on `--resume` and `--again`.
