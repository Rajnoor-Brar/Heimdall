# P0 · Audit: every place a combined group or `shards` is meant

Stage 1 work inside the plan: read, change nothing. Its output is `.plans/audits/shards/`, which the rounds P1–P6 are written from.

## What is read

- **`combine`:**
  - `post.py:149-209` (`plan_combined`, `run_combined`, `MERGE_TAG`, `COMBINED`);
  - `session_plan.py` and `session.py`, where the combined stages are planned, run and said;
  - `stages.py`;
  - `record.py`, where a combined group's completeness is read.
- **Readers of a combined group's folder:** `plot_data.py`, `plotdoc.py`, `plot_checks.py`, `sweep_sets.py`; stats (`framework/stats/`) and reports, by grep for `combined` and `<cfg>/<group>`.
- **`shards` (to be `copies`):**
  - `tools.py:137-215` (`_shard`, `_retarget`);
  - `execute.py`'s `deal` and `events_of`;
  - `execute_prelim.py:142`;
  - `tools_point.py:32` (`shard`);
  - `post.py:133` and `plot_data.py:237` (`interface.shard`);
  - `house_explain.py:259`, `cli_house.py:353`;
  - the schema's `[tool.shards]`;
  - `test_shards.py`.
- **Identity and library:**
  - `identity.identity_parts`, `seed_basis`;
  - `record.assign_seeds`;
  - `library.key`, `link`, `entries`, `adopt`;
  - what `tests/golden/identity_parts.json` holds for the combine fixtures (`seed_sweep.toml` and any other `combine`).
- **Schema:** `[errand.combine]`, `[cfg.combine]`, `events` (the list form, `count_name`), `suffix`, `prefix`.
- **Cores:** `execute.cores_parts` and `cluster.cpus`, for shards as the unit of scheduling, and the concurrency audit's K1 and K3.

## Each finding gives

The touch point's `file:line`, what it assumes of a group or of `shards`, and what this plan changes there, plus a test that fails on today's code once the phase builds it.

## Verified when

`.plans/audits/shards/00_Index.md` lists every touch point. A grep for `combine`, `COMBINED`, `MERGE_TAG`, `shards` and `.shard` finds none it does not list.
