---
id: live-run-chains
summary: a run is a chain of attempts, its id its first attempt's; a resume and an --again add an attempt; history lists show a run once, with its attempts
affects: runs-listing, live-runs, run-queue
issue: I-201
---

# A run as a chain of attempts (live)

## Now holds

- An entry has `chain`, its run's id (its first attempt's), and `attempt`, its place in the chain (1, 2, …). A first launch writes its own id and 1 (`runs.begin`).
- A relaunch, `heimdall runs --resume` or `--again` (`cli_runs.relaunch_entry`), hands its new attempt `HEIMDALL_CHAIN = "<chain> <attempt>"` beside `HEIMDALL_RUN_ID`: the chain's id, and one more than its last attempt. `runs.given_id` takes both out of the environment, where the id was popped before, and the entry begun under that id holds them. A malformed value starts a chain of its own.
- `runs.chain_of(entries, entry)` gives a chain's attempts in the order they began; `runs.chain_id` its id. An old entry, with no `chain`, is chained by its `resumed_by` links walked both ways. An old `--again` wrote no link, so it is a chain of its own. `runs/` is never rewritten.
- A history list (`--N`, `--week`, `--month`) and `-i JOB` show a run once: its latest attempt's block, with a line after its time line, `attempts: 1 paused 11-03 18:00 · 2 stopped 11-04 02:10 · 3 done 11-04 06:12` (each attempt's number, its shown state in its colour, its end, `~` before a lost one's guess). A chain of one has no such line. `--5` counts runs, not attempts. The current list is unchanged (`house_status._listed`, `attempts_of`).
- `id:<t>` (or a bare tail) naming a run's id, its first attempt's, names its latest attempt; any other attempt's id names that attempt (`session_jobs.run_ref`). So `--again`, `--forget` and `--cancel` by a run's id act on what it is now.
- A run is pruned whole, once its last attempt ended `KEEP_DAYS` ago (`runs.prune`): its first attempt never goes before its last.
- `heimdall runs --json` gains `chain`, `attempt` and `attempts`, a list of `{id, state, started, ended}`.

## No longer holds

- An `--again` was a run of its own, unlinked to the run it repeated, and a history list showed each attempt as a run.

## Decisions

- **V447** A run's id is its first attempt's, and a resume or an `--again` adds an attempt to it: one run, one name, however often it is paused or repeated. No second id (a UUID) is made: the first attempt's id is already unique.

## Stable pages need

- `runs-listing`: "Resuming and running again" (an attempt, and a chain's id); a history list's block and its `attempts:` line; `--json`'s keys.
- `live-runs`: an entry's fields `chain` and `attempt`; `HEIMDALL_CHAIN`; pruning by run.
- `run-queue`: a job named by a run's id is its latest attempt.
