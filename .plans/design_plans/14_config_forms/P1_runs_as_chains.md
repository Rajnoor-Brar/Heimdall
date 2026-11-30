# P1 · A run as a chain of attempts (suggestion 8)

## Wanted

`heimdall runs` history shows when a stopped or paused run was run again. A run has one id that lasts across pauses and reruns, and each process is one attempt of it.

## Context

- **An entry is one launch, not one PID.** Its id is `<YYYYmmdd-HHMMSS>-<host>-<4 hex>` (`runs.new_id`, `runs.py:226`; `ID`, `:64`), and its `pid` is a separate field.
- **`--resume`** chooses the new id first, hands it over as `$HEIMDALL_RUN_ID` (`ID_VAR`, `:67`), and marks the paused entry `resumed_by` (`:141`). So a resumed chain can already be walked backwards.
- **`--again`** (`cli_runs.again_run`, `:267`) "leaves the old entry as it is" ([runs-listing](../../../docs/stable/internals/runs-listing.md)). It writes no link.
- **The current list** orders a resumed run by its chain's first start (`house_status.py:161`). The history lists (`--5`, `--week`) show each entry by itself.
- **Work dir 1's registry** holds real chains (read only): `20261103-110653-…-4dab` paused, `resumed_by` `20261103-231149-…-90d4`.

## Options

| | Form | For | Against |
|---|---|---|---|
| A | **The run's id is its first attempt's id** (recommended). Each entry writes `run` (that id) and `attempt` (1, 2, …) | the form is kept, so `id:<tail>` references, sorting and the host still work; no new format; one id names the run in every list | none found |
| B | a UUID4 for the run, the entry ids kept as attempts | what was asked | not sortable or readable; a third id form to type; a second id beside the entry's |
| C | nothing new: history walks `resumed_by` | no change to entries | `--again` stays unlinked; every reader walks the chain |

**`--again`:** it joins the chain (`again_of` on the new entry, the chain's `run` carried). That is what "note when stopped runs have been rerun again" asks. A run that is pending or going still refuses `--again`.

## Shape

- **The history block** has one block per run, its attempts on one line:

  ```
  attempts: 1 paused 11-03 18:00 · 2 stopped 11-04 02:10 · 3 done 11-04 06:12
  ```

  The block's state is the last attempt's, and it is ordered by the last attempt's end.
- **A JOB reference** `id:<t>` matching a run's id names its latest attempt. Matching an older attempt's id names that attempt, as now.
- **Old entries** have no `run`. They are chained when read: `resumed_by` backwards, and none for `--again`. `runs/` is never rewritten.

## Not yet specified

- Do `--forget` and `--cancel` act on the run or on the attempt? Recommended: the attempt, which is what they act on today. Said in the block.

## Check

`tests/runner/test_runs*.py`, `test_house_status*.py`. A new test makes a pause, a resume and an `--again`, then lists history: one block, three attempts.
