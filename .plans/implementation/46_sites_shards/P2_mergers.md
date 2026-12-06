# P2 · Mergers (design 22 P2)

**P2.1** (S). [22 P2](../../design_plans/22_shards/P2_mergers.md) whole:
- the `merger` category, with `merge` moved into it;
- `{shards}` as a listed value;
- a producing tool's `[shard]`: `handler`, plus `append` and `stack` as tables of the handler's options, plus `args`;
- Rivet's `[shard]`;
- the folder checks;
- the two plan-time refusals: a mode the tool does not declare; a product written in a shard without a handler.

- Acceptance: the phase's checks (Rivet's argv with `-e` in `append` and without in `stack`; an `exec` merger with `{shards}` and `args`; each refusal; a handler that is no merger refused).
- Check: `python -m pytest -q tests/runner/test_mergers.py tests/runner/test_house.py`; `heimdall utils check` on the shipped folders.
- Files: `framework/tools/merge/tool.toml`, `framework/tools/rivet/tool.toml`, `tools_folders.py`, `tools_cards.py` (`combiner()`), `tools_argv.py` (`{shards}`), `tests/runner/test_mergers.py` (new).
- Blocked by: P1.1.
- Log:
- 2026-12-06 P2.1 done: the `merger` category (`merge` one, its argv `{shards}`), a tool's `[shard]` (`handler`, `append`, `stack`, `args`) checked at load, Rivet's handler, `tools_cards.shard_handler` (the two plan-time refusals) and `merger_argv`; the old `[shard] merge` told apart by its keys (V572). Check: test_mergers 16 passed (all 16 failed at bare HEAD 147c4cf); with test_house, test_copies, test_combine, test_identity_golden, test_merge_yoda, test_tool_path, test_cards_tools, test_tool_packages, test_set_merge, test_docs: 878 passed, 1 failed (test_docs' cited notes: V558/V559 in another session's uncommitted round 44 files); slow test_gates_combine and test_gates_shards (rivet-merge run through `{shards}`): 2 passed; `heimdall utils tools` loads every shipped folder, merge a merger.
