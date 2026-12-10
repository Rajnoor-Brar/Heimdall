# P2 · Identity, the plan and the quorum's merges

**Acceptance**
- **K = 0:** every identity is byte-equal to the old code's. A test plans a split, a combine and an unsharded point and
  compares each `identity_parts` and key with values written down from the old code (written first, on the old code).
- **K > 0:** the merged point's identity parts gain `spares: K`. Its shards' identities are those of shards 1 … N + K.
- `PointPlan` of a merged point carries `quorum` (N).
- **The merges for a set:** `tools.merged_for(plan, used)` returns the merged plan with its merge steps' inputs only the
  `used` shards' products, in shard order. Its identity is the plan's. Calling it with every shard gives the old argv.
- **`--plan`** (`session_plan.tree_lines`) heads the tree with `20 of 25 shards (5 spare): the first 20 complete are
  merged`, and marks shards N + 1 … N + K `spare`.

**Files**
- `framework/runner/tools.py`: `plan_unit`, `_merged`, the new `merged_for`. If `tools.py` would pass 800 lines, the
  quorum's helpers go to `framework/runner/quorum.py` instead.
- `framework/runner/session_plan.py`
- `docs/live/spare-shards.md`

**Check**
```
python -m pytest -q tests/runner/test_identity.py tests/runner/test_tools.py tests/runner/test_session_plan.py tests/runner/test_sizes.py
```
Seam: `tools.plan_unit` on a fixture errand, and `--plan`'s text.

Blocked by: P1

## Log
- 2026-12-08: done; see 00_Plan.md Progress and Implementation_Notes.md.
