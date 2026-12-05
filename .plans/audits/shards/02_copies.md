# Copies: today's `shards = K` and `Interface.shard`

Today's `shards = K` (V31) makes K copies of one consumer table, fed by dealing. Design 22 renames it `copies` (P1.1) so that "shard" means P3's.

| # | Touch point | Assumes | Changed by | A test that fails today once built |
|---|---|---|---|---|
| C1 | `config_model.py:233` (`Tool.shards`), `:236` (`Tool.shard_of`, round 45); `config.py:308` | a table key `shards` | P1.1: `copies`, `copy_of`; `shards` read until 2027-01-01, said once | `test_copies`: `shards = 4` plans as `copies = 4` and is said retired |
| C2 | `tools.py:5, 137-215` (`_shard`, `_retarget`), `:191` | names `shard`, folder `logs/<point>/shards/`, copy tags `<tag>.<i>` | P1.1: `_copies`, `logs/<point>/copies/` | `test_copies`: the copies' products under `copies/` |
| C3 | `tools_point.py:32` (`Interface.shard`); readers `tools.py:279, 315`, `post.py:133, 152`, `plot_data.py:237`, `record.py:559` | a copy's product is technical, not the point's | P1.1: `Interface.copy` | — (a rename; the existing tests) |
| C4 | `execute.py:326` (deal), `:811`; `execute_prelim.py:142`; `paths.py:92` | the words "shards" for copies | P1.1 | — |
| C5 | `framework/tools/rivet/tool.toml:34-37` (`[shard] merge = "merge"`); `tools_folders.py:31` (`"shard": {"merge"}`) | `[shard]` names the copies' merge | P1.1: `[copies] merge`; P2.1 gives `[shard]` its new meaning (`handler`, `append`, `stack`, `args`) | `test_mergers`: a folder's `[shard] merge` refused, naming `[copies]` |
| C6 | `house_explain.py:259`, `cli_house.py:353` | `tools.<tag>.shards` explained | P1.1 | — |
| C7 | `schema/run.toml` `[tool.shards]` | the key | P1.1: `[tool.copies]` | `test_copies` |
| C8 | `session_plan.py:268` (round 45's crowded note: "lower threads, shards or parallelism") | the word | P1.1 | — |
| C9 | `execute.py` `cores_parts` (round 45: `step.tool.shard_of`) | a sharded table's copies are its instances | P1.1 (`copy_of`); P4.1 (shards as the unit, each its own point-sized demand) | `test_parallel`'s weighted test under the new name |

Tests: `test_shards.py` (9 lines) becomes `test_copies.py`; `tests/integration/test_gates_shards.py` (8 lines) follows.
