---
id: live-run-chains
summary: a run is a chain of attempts, its id its first attempt's; a resume and an --again add an attempt; history lists show a run once, with its attempts
affects: runs-listing, live-runs
issue: I-201
---

# A run as a chain of attempts (live)

## Now holds

- An entry has `chain`, its run's id (its first attempt's), and `attempt`, its place in the chain (1, 2, …). A first launch writes its own id and 1 (`runs.begin`).
- A relaunch, `heimdall runs --resume` or `--again` (`cli_runs.relaunch_entry`), hands its new attempt `HEIMDALL_CHAIN = "<chain> <attempt>"` beside `HEIMDALL_RUN_ID`: the chain's id, and one more than its last attempt. `runs.given_id` takes both out of the environment, where the id was popped before, and the entry begun under that id holds them. A malformed value starts a chain of its own.
- `runs.chain_of(entries, entry)` gives a chain's attempts in the order they began; `runs.chain_id` its id. An old entry, with no `chain`, is chained by its `resumed_by` links walked both ways. An old `--again` wrote no link, so it is a chain of its own. `runs/` is never rewritten.

## No longer holds

- An `--again` was a run of its own, unlinked to the run it repeated.

## Decisions

- **V447** A run's id is its first attempt's, and a resume or an `--again` adds an attempt to it: one run, one name, however often it is paused or repeated. No second id (a UUID) is made: the first attempt's id is already unique.

## Stable pages need

- `runs-listing`: "Resuming and running again" (an attempt, and a chain's id).
- `live-runs`: an entry's fields `chain` and `attempt`; `HEIMDALL_CHAIN`.
