---
id: runs-listing
summary: how heimdall runs finds the Runs a machine knows, the state it gives each, and how a Run is named
code: framework/core/watcher/runs.py, framework/core/watcher/find.py, framework/core/cli/runs.py, framework/core/offices/workdirs.py
---

# Which Runs `heimdall runs` lists

There is no registry of runs. `core.watcher.runs` looks for `records/**/logs/attempts.jsonl` in every work dir this machine knows (`workdirs.toml`, kept by `heimdall utils recognise` and `setup`), in the one it is run in, and in `$HEIMDALL_RECORDS`. A Run is listed because its folder is there, so a copied, fetched or reinstated Run lists itself, and a deleted one is gone.

The app's Runs page is the same list ([views](views.md)).

## A Run's state

From the last launch's lines in `attempts.jsonl`, and what is in `live/`:

| State | When |
|---|---|
| `live` | begun, no `end` line, and its staff's `endpoint` or `overseer.state` is there |
| `waiting` | the same, and its next overseer's job has not started; it says which |
| `queued` | in a chain, before its turn |
| `done`, `failed`, `stopped` | its `end` line's verdict; `stopped (chain gone)` for a queued Run whose chain was killed |
| `lost?` | begun, with no staff and no end. The next launch closes it as `lost` |

A Heimdall 2 Run is not listed; a line says how many were left out ([run-tree](run-tree.md)).

## A Run's name

A Run is named by its address, `<A>/<E>/<R>`, or any unique tail of it (`runs.resolve`); a tail two Runs share is refused, naming them. `heimdall log`, `show`, `status` and `u-rec` take an address too, with `/<point>` and `/<tool>` after it (`core/tools/targets.py`), and `<site>:<A>/<E>/<R>` for a fetched one.

Which options list what: [commands](../../reference/commands.md).
