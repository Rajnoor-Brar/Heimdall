---
id: live-sunset-2027
summary: the old names that were read until 2027-01-01 are refused now, each naming its new one
affects: validation, scale, chains, slurm, tools-rivet, everyday, environment, runs-listing
issue: I-211
---

# The 2027-01-01 sunset

## Now holds

Each old name below is refused, naming its new spelling; none is read, said once, or dated. A refusal of a key names `forge/rewrites/old_names.py`.

- `[cluster]` (a file's table, `-D cluster.<key>`, machine.toml's, heimdall.toml's) is `[slurm]`.
- `shards = K` on a tool table is `copies`; `[shard] merge` in a tool folder is `[copies]`.
- `pre` / `post` (`[errand]`, `[cfgs.<k>]`) are `before` / `after`.
- The 19 moved commands typed bare (once `heimdall stats`) are `heimdall u-res stats` and the like; once `heimdall library ACTION`, now `heimdall u-lib ACTION`.
- Gone (once `heimdall watch`, once `heimdall stop`): `heimdall runs -w [JOB]`, `heimdall runs -s [JOB]` (`[heimdall.watch]`, `[heimdall.stop]` too).
- `heimdall cluster …` is `heimdall run … --with slurm`.
- `$HEIMDALL_MACHINE`, set with `$HIMINBJORG` unset, is refused by the loaders (`gjallarhorn.sh`, `env/heimdall_env.sh`, `launch.sh`, `install.sh`, `bin/heimdall`, the container shim) and `paths.himinbjorg()`; no root is guessed. The loaders no longer export it.

`runs.again` still reads a stored bare `stats` as `u-res stats`. `rewrites/old_names.py` (in `forge/`, not run) rewrites a work dir's `configs/`, `heimdall.toml` and records' snapshot configs; a tool folder's `[shard]` and machine.toml are renamed by hand.

## No longer holds

The pages naming a date ("read until 2027-01-01", "hidden aliases until", "once `pre`") are out of date until crystallised.

## Decisions

- **D30.1** Drop all, no support period or date (the developer, 2026-12-15); a dropped name is refused naming its new spelling, never ignored.
- **D30.2** `$HEIMDALL_MACHINE` alone is refused, not read: it would name a root the old name did not.
- **D30.3** `watch`/`stop` parsers and handlers are removed, not hidden.

## Stable pages need

`guide/validation` (C17), `guide/scale`, `guide/chains`, `guide/slurm`, `tools/rivet`, `start/everyday`, `setup/environment`, `internals/runs-listing`, and decisions V487, V568–V572, V590, V571: the dated sentences replaced by the refusals.
