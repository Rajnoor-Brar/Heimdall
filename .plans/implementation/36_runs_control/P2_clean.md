# P2 `heimdall runs --clean`

Design: [design 17 P2](../../design_plans/17_runs_control/P2_clean.md).

## Steps

**P2.1 The selection and the remover** (`runs.py`). `remove_entry(path)` holds the four unlinks `prune` does, and `prune` uses it. `clean_selection(now, older_days, states)` returns `(remove, kept)`: chains of this user's entries, each with its last end. A chain goes when every attempt ended (`state_of(...).ended` and not paused), its last end is before the edge, and (with states) its latest attempt's word is in them. It is kept, with the reason, when a live entry names one of its ids in `queued_to`, `queue`, `resumed_by` or `dispatched_from`.
- Check: `tests/runner/test_runs.py -k clean`.
- Blocked by: —. Log: —

**P2.2 The command** (`cli_parse`: `--clean`, `--older DAYS`, `--all`, `--state S[,S]`, `--keep-logs`, `--plan`, `--yes`; `cli_runs.clean_runs`). It prints a line a chain (id, state, end, and the `heimdall runs --again` it ends), then the kept chains with their reasons, then `type clean to remove N runs`. `--plan` prints and stops. The filters are refused without `--clean`. On a read-only root, it is refused.
- Check: `tests/runner/test_runs.py -k clean`. A scratch registry: a done chain of 3, a paused chain, a queued follower of an ended run, a lost run. `--all --yes` removes the done chain and the lost run, and keeps the other two with their reasons. `--plan` leaves the file list unchanged.
- Blocked by: P2.1. Log: —
