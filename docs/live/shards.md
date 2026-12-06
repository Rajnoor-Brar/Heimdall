---
id: live-shards
summary: design 22 as built: a table's copies (once shards), the old name read and said; mergers and a tool's [shard] handler
affects: scale, chains, identity, errand-file, tools-rivet, tools-merge, tool-contract
code: framework/runner/tools.py, framework/runner/config.py, framework/runner/errors.py, framework/runner/tools_folders.py, framework/runner/tools_cards.py
issue: none
---

# Shards and copies (live)

## Now holds

- **`copies = K` on a tool table** (round 46 P1.1, design 22 P1) is what `shards = K` was (V31): K processes of the table in its group, each on a share of the events its producer deals, merged into the table's `output` by its folder's merge tool, named in the folder's `[copies] merge` (Rivet's: `merge`, rivet-merge -e). `tools._copies` plans them; the copies' products are technical (`Interface.copy`), and a copy's table names its own (`Tool.copy_of`), so its cores count with the table's.
- **`shards` is read as `copies` until 2027-01-01** (`config._retired`, before a run file is walked): a tool table's `shards = K` plans as `copies = K`, with the same identities, and `heimdall: [tools.<name>] shards is now copies (the old name is read until 2027-01-01)` is said once a process on stderr (`errors.say_retired`). A table with both is refused.
- **The copies' files are still written under the point's `shards/`** (`<records>/…/logs/<point>/shards/jets.s<i>.yoda`). The folder is in each copy's argv, so in every such point's identity: renaming it would rerun every point with copies, and the golden identity file holds it.
- **The `merger` category** (round 46 P2.1, design 22 P2): a tool folder that merges shard products. `merge` (rivet-merge) is one (`[tool] category = "merger"`); a user's own is an `exec` folder of that category. A merger's argv takes `{shards}`, a listed value: the files it merges, in order (a copied table's copies, a combined group's points, a point's shards), beside `{partial:output}` and its `[options]`. `merge`'s argv is `{shards}` where it was `{inputs}`: the same files, so no identity moves. `combine` merges with the merger whose `[outputs] combines` names the product (`tools_cards.combiner`).
- **A producing tool's `[shard]`:** `handler`, the merger folder that merges its shard products, and each mode it allows, `append` or `stack`, a table of the handler's options it sets, with `args`, more arguments appended. Rivet's: `handler = "merge"`, `append = { equivalent = true }` (`-e`: replicas, statistics added, σ averaged), `stack = { equivalent = false }` (sub-processes, cross sections added). Checked when folders load (`tools_folders._check_shard`, `_check_handlers`): a handler that is no folder or no merger, a mode's option the handler lacks, a mode that is no table, a `[shard]` that allows no mode, each refused naming it.
- **What a plan refuses** (`tools_cards.shard_handler`, P3's planning calls it): a mode a tool's `[shard]` leaves out, naming the modes it has; a tool that writes a product inside a shard and has no `[shard]`, naming the tool and the product. `tools_cards.merger_argv` builds a handler's command for a mode, and `merge_files` runs it.
- **A folder's `[shard]` is the old `[copies]` only when it holds `merge` and no `handler`** (`tools_folders._spec`): the two meanings share the table's name until 2027-01-01, told apart by their keys.

## No longer holds

- `shards = K` as a table's key (V31's name): it is `copies`, the old name read until 2027-01-01. A tool folder's `[shard] merge` is `[copies] merge`, `[shard]` read as `[copies]` until 2027-01-01 and said once (`tools_folders._spec`).

## Decisions

- **V568** `shards` is `copies` (round 46 P1.1, design 22 P1), read until 2027-01-01 and said once a process; a table with both is refused; a folder's `[shard]` is `[copies]`, read the same way. The folder the copies write stays `shards/`, as it is hashed in each such point's identity (the plan's `logs/<point>/copies/` against its own "the golden identity file is unchanged": the identity won). Gave up: the folder's rename, which reruns every point with copies.
- **V572** A folder's `[shard]` is design 22's handler table; the old `[shard] merge` (now `[copies] merge`) is told from it by its keys, `merge` without `handler`, and read as `[copies]` until 2027-01-01 (round 46 P2.1). A mode's table may carry `args`, appended to the handler's argv, beside the handler's options (design 22's writing choice). Gave up: refusing the old form outright before the date every alias has.

## Stable pages need

- `scale`, `tools-rivet`, `errand-file`, `tools/merge`, `tool-contract`, `chains`' decisions (V31): `shards` → `copies`, `[shard] merge` → `[copies] merge`; the folder stays `shards/`.
- `tool-contract`: the `merger` category among the categories, a `[shard]` section (`handler`, `append`, `stack`, `args`), `{shards}` among the placeholders; `tools/merge`: a merger, `{shards}`, Rivet's handler; `tools-rivet`: its `[shard]`.
