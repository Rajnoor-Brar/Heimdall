---
id: live-shards
summary: design 22 as built: a table's copies (once shards), the old name read and said
affects: scale, chains, identity, errand-file, tools-rivet
code: framework/runner/tools.py, framework/runner/config.py, framework/runner/errors.py
issue: none
---

# Shards and copies (live)

## Now holds

- **`copies = K` on a tool table** (round 46 P1.1, design 22 P1) is what `shards = K` was (V31): K processes of the table in its group, each on a share of the events its producer deals, merged into the table's `output` by its folder's merge tool, named in the folder's `[copies] merge` (Rivet's: `merge`, rivet-merge -e). `tools._copies` plans them; the copies' products are technical (`Interface.copy`), and a copy's table names its own (`Tool.copy_of`), so its cores count with the table's.
- **`shards` is read as `copies` until 2027-01-01** (`config._retired`, before a run file is walked): a tool table's `shards = K` plans as `copies = K`, with the same identities, and `heimdall: [tools.<name>] shards is now copies (the old name is read until 2027-01-01)` is said once a process on stderr (`errors.say_retired`). A table with both is refused.
- **The copies' files are still written under the point's `shards/`** (`<records>/…/logs/<point>/shards/jets.s<i>.yoda`). The folder is in each copy's argv, so in every such point's identity: renaming it would rerun every point with copies, and the golden identity file holds it.

## No longer holds

- `shards = K` as a table's key (V31's name): it is `copies`, the old name read until 2027-01-01. A tool folder's `[shard] merge` is `[copies] merge`, `[shard]` read as `[copies]` until 2027-01-01 and said once (`tools_folders._spec`).

## Decisions

- **V568** `shards` is `copies` (round 46 P1.1, design 22 P1), read until 2027-01-01 and said once a process; a table with both is refused; a folder's `[shard]` is `[copies]`, read the same way. The folder the copies write stays `shards/`, as it is hashed in each such point's identity (the plan's `logs/<point>/copies/` against its own "the golden identity file is unchanged": the identity won). Gave up: the folder's rename, which reruns every point with copies.

## Stable pages need

- `scale`, `tools-rivet`, `errand-file`, `tools/merge`, `tool-contract`, `chains`' decisions (V31): `shards` → `copies`, `[shard] merge` → `[copies] merge`; the folder stays `shards/`.
