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
