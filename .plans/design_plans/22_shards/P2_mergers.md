# P2 · Mergers: a tool folder's shard handler

## The work

- **The `merger` category:** a tool folder that merges shard products. `merge` (`rivet-merge`) moves into it. A user's own is an `exec` folder of that category.
  - Its argv takes `{shards}`, the listed value: one argument per shard's output of that product, in shard order, as `{inputs}` is listed today. It also takes `{partial:output}` and its `[options]`.
  - Its `[outputs]` says what it merges (`combines` today).
- **A producing tool's `[shard]`:**

  ```toml
  [shard]
  handler = "merge"
  append  = { equivalent = true }    # the handler's [options] this mode sets
  stack   = { equivalent = false }
  ```

  - `handler` names a merger folder.
  - Each mode present is a table of the handler's options, and also any extra arguments: `args = ["--…"]`, appended.
  - A mode left out is refused for that tool.
- **Rivet:** `handler = "merge"`, with `append` and `stack` as above.
- **Checks of a folder** (`heimdall utils check`, the folder tests): `handler` names a merger; each mode's options are the handler's; `append` or `stack` is a table.

## Refusals at plan time (P3 uses them)

- A mode the tool's `[shard]` does not declare, naming the tool and the modes it has.
- A tool that writes a product inside a shard and has no `[shard]`, naming the tool and its product.

## Checks

- Tests: Rivet's handler argv in `append` (`-e`) and in `stack` (none); an `exec` merger with `{shards}` and extra `args`; an undeclared mode refused; a product without a handler refused; a handler naming a folder that is no merger refused.
- `heimdall utils check` on the tool folders.

Blocked by: P1 (the `[shard]` table freed).
