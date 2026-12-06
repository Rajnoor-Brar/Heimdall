# P3 · A point planned as shards and merges (design 22 P3)

The design is [22 P3](../../design_plans/22_shards/P3_planning.md): the forms, the sizing rule, the tree, the identity, seeds, the library.

**P3.1 The forms and sizing** (S):
- `combine` read as `{ <quantity> = "append" | "stack" }`, with the list form read as `append`;
- `shards` and `shard_events` on a configuration (gate 1 item 9's precedence);
- `combine = { events = "append" }` (item 11).

All three are checked at `--plan`, the sizes said there.
- Check: `python -m pytest -q tests/runner/test_shards_plan.py -k "form or size"`.

**P3.2 The shards and the tree** (M).
- `session_plan` plans each point as its shards: each is a `tools.plan_point` with its values and its events, its tags, and `shard<k>` for an index with shard 1 carrying none (item 10).
- Then the merge levels (`append` before `stack`, one level a mode) and the groups that run once.
- `PointPlan` gains `shards: list[PointPlan]` and `tree`; a plain point has none. Find what reads `plan.point` and `plan.groups` in P0's audit before choosing the field names.
- Check: `python -m pytest -q tests/runner/test_shards_plan.py -k "tree or seeds or library"`.

**P3.3 The point's identity** (M, gate 1 item 1, approved).
- `identity_parts` of a point with shards: its shards' identities in order, each merge's handler identity (folder parts and argv with the mode's options), the tree, and what runs once.
- A shard's `identity_parts` stays what a point with its values has today.
- `tests/golden/identity_parts.json` is regenerated for the combine fixtures only, its diff read line by line: every changed entry is a combined point, and none other changes.
- Acceptance:
  - each shard of the seed-sweep fixture has the identity the replica point has at `f339de9` (computed at that commit into the test's data, not by the new code);
  - adding `s5` plans only `s5` and the merges;
  - `events = 1M` with `shards = 3` plans 333,334, 333,333 and 333,333;
  - shard 1 of a split equals an unsharded point of S events;
  - swept events share their first shards.
- Check: `python -m pytest -q tests/runner/test_shards_plan.py tests/runner/test_identity_golden.py tests/runner/test_combine.py`.

**P3.4 `--plan` and `--why`** (S): the tree printed (shards with tag, events, seed, `library <key16>` or `to run`; each merge with level, mode, argv; then what runs once). `--why` names a changed shard or handler.
- Check: `python -m pytest -q tests/runner/test_shards_plan.py -k "plan_text or why"`.

Files: `session_plan.py`, `tools.py`, `tools_point.py`, `identity.py`, `config_model.py`, `config.py`, `post.py` (`plan_combined` retired from planning; its readers kept for P6's old Runs), the schema (own hunks), `tests/golden/identity_parts.json`, `tests/runner/test_shards_plan.py` (new). Blocked by: P2.

Log:
- 2026-12-06 P3.1 done: `combine` a table of modes (the list read as `append`, a compound's lead field as in the list), `shards` and `shard_events` on [errand] and a configuration (`config._split`: S wins, `shards` set aside said in `shard_note`; with both and no `events`, their product), `config_model.shard_sizes`. `--plan` says the note from P3.4, which prints the tree. Check: test_shards_plan -k "form or size": 14 passed (new); the files that name combine, test_config*, test_schema*: 1048 passed, 1 failed (test_plot's palette wrap, another session's, failing at bare HEAD).
- 2026-12-06 P3.2–P3.4 done: a sharded configuration's points as their shards and merged points (`tools.units`, `plan_unit`, V573), the tree, the identity (the golden diff the seed-sweep fixture's alone, read: 20 replica keys renamed with identical parts, 4 merged points), seeds and library keys a shard's, `--plan`'s tree and `--why`'s shards. Off the plan (Notes): the fixture's `events`, the shard chain's cut, the code in `tools.py` and no `shards.py`, `serials._point_names`. Check: test_shards_plan (37), test_identity_golden, test_combine, test_copies, test_serials, test_plan, test_imports, test_sizes in the worktree at 3e8e455 with P3 alone (below).
