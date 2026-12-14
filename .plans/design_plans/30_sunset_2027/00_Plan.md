# Design 30: the 2027-01-01 sunset

Stage 2 of [work](../../../docs/rules/work.md). Source: the audit of 2026-12-15 (every "until 2027-01-01" in code, read from the code). **Status: gate answered 2026-12-15 ("drop all", "no support or deadline", the rewrite script made and not run); built 2026-12-15, awaiting review.**

## Context (read from the code)

| # | Old form | New | Read at |
|---|---|---|---|
| 1 | `[cluster]`, `-D cluster.<key>` | `[slurm]` | `config._retired`, `paths._slurm_table`, `config_imports`, `house_explain.TABLES`, `recipes/build_stack.py` |
| 2 | `shards = K` on a tool table | `copies` | `config._retired` |
| 3 | `[shard] merge` in a tool folder | `[copies]` | `tools_folders._spec` |
| 4 | `pre` / `post` | `before` / `after` | `config._retired` |
| 5 | 19 bare names (`groups.MOVED`), `library ACTION` | `u-*` groups, `u-lib ACTION` | `groups.canonical`, `groups.ungrouped`, `groups.now` |
| 6 | `watch`, `stop` | `runs -w`, `runs -s` | `groups.FOLDED`, `cli_runs.watch_named/stop_named` |
| 7 | `heimdall cluster …` | `run … --with slurm` | `groups.SPELLED` |
| 8 | `$HEIMDALL_MACHINE` | `$HIMINBJORG` | `paths.py`, `launch.sh`, `install.sh`, `gjallarhorn.sh`, `env/heimdall_env.sh`, `framework/bin/heimdall`, `recipes/{machine,build_stack}.py`, `recipes/platforms/container/shim.sh`, `tests/conftest.py` |

Claims re-verified: I-211 covers only 5 and 6 (not 7, the keys or 8). Not part of this: the `shards/` folder (in every point's identity), `library = "only"` (already refused since 2026-11-30).

## Decision log

- **D1 (2026-12-15)** Drop 1–8, all of them.
- **D2** A dropped form is refused naming its new spelling (as `[stats] bars`, `groups.NEW`); never silently ignored. For 8: with `HEIMDALL_MACHINE` set and `HIMINBJORG` unset, the loaders and `paths.py` refuse naming `HIMINBJORG`; no fallback to `~/Himinbjorg`. *(Recommended at the gate; "drop all" taken to accept it.)*
- **D3** `say_retired` and its callers go; refusals use `HeimdallError` with `hint`.

## Answered 2026-12-15

Timing: refusals live at once, no date check. Rewrite script: made, `forge/rewrites/old_names.py`, not run (the developer's order). Stored argv: `runs.again` keeps its bare-`stats` reading.

## Not yet specified (closed above)

- **Timing:** build now with the refusals live at once, or ship them dated to switch on at 2027-01-01? Recommend now: a date check is code that must be deleted again.
- **Rewrite script:** a `forge/rewrites/` script for work dirs holding 1–4 (work.md § Rewriting a work dir; only on order, dry run first). Recommend yes if any work dir still uses them.
- Stored argv: `runs.again` must keep reading a stored bare `stats` as `u-res stats` (I-211).

## Phases

1. P1 keys 1–4 → refusals; tests become refusal tests; schema and `run.schema.json` regenerated (generated, not hand-edited); `docs/reference` text "Once `pre`, read until…" removed at its source in `framework/schema/run.toml`.
2. P2 commands 5–7 → refusals (I-211); `test_groups`; `docs/live/command-groups.md`.
3. P3 env 8 → refusals in every loader; rc blocks on disk named in the message (`bifrost --shell install`). Ask-first: touches `launch.sh`/`install.sh`; no live state rewritten.
Each: named check `python -m pytest -q tests/runner/<its tests>` under `taskset -c 0-5 nice -n 10`; live doc in the same commit.

## Always / Never

Always: one concern a commit, staged by path. Never: touch `tests/reference/`, a real work dir, or push.

## Progress

Built in one pass (phases 1–3 together): refusals in `config._retired`, `config_imports._form`, `paths`, `tools_folders`, `groups`, the loaders; `watch`/`stop` parsers and handlers removed; tests turned into refusal tests; live doc `docs/live/sunset-2027.md`; `forge/rewrites/old_names.py` (checked on an in-memory sample only). Fast suite: see the review. Not done: stable pages (crystallise), a tool folder's `[shard]` in Himinbjorg's tools (live state, by hand).
