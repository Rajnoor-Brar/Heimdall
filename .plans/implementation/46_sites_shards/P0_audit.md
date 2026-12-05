# P0 · The shards audit (design 22 P0)

**P0.1** (S). Read only, as [22 P0](../../design_plans/22_shards/P0_audit.md) says. Add design 19 P2's touch points, which this round reshapes in the same files:
- `cluster.py`'s array (`:140-142`), `jobs.toml` (`keep`, `:353`), `cpus` (`:234`), `refusals`, `active`;
- the three `squeue` parsers (audit S3);
- every reader of `[cluster]` and of `heimdall cluster` (`cli.py`, `cli_parse.py:449-470`, `config_check.py`, `session_plan.py`, docs).

- Output: `.plans/audits/shards/00_Index.md` and a file per area. Each touch point gives its `file:line`, what it assumes, the phase of this round that changes it, and a test that would fail on today's code.
- Check: `git grep -n -E "combine|COMBINED|MERGE_TAG|shards|\.shard\b|\[cluster|heimdall cluster|HEIMDALL_MACHINE" -- framework tests docs` finds no file the audit does not list (the audit holds the sweep's command and its count).
- Blocked by: round 45 reviewed.
- Log: 2026-12-06: written, `.plans/audits/shards/` (an index of the sweep's 169 files, 833 lines, and six areas' findings). The check: a script compares the sweep's file list with the index's table, and finds none unlisted. Done.
