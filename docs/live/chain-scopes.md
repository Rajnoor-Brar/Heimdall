---
id: live-chain-scopes
summary: pre and post written as the chain's { before } first entry and { after } last entry; [errand] before/after; pre/post read until 2027-01-01
affects: chains, scale, stages, errand-file, programs, cluster
issue: none
code: framework/runner/config_chain.py, framework/runner/config.py, framework/schema/run.toml, framework/runner/session_plan.py
---

# The chain's scopes (live)

## Now holds

- **A chain's first entry may be `{ before = [...] }` and its last `{ after = [...] }`** (round 49, design 23 P2), each a list in the chain's own form: the tools run once before every point (the pre stage) and once after them (the post stage).

  ```toml
  [cfgs.study]
  chain = [
    { before = ["fetch"] },          # once, before every point
    ["pythia", "rivet"],             # each point
    "yd2rt",
    { after = ["merge", "fit"] },    # once, after every point is complete
  ]
  ```
- **They are planned exactly as `pre` and `post` were** (`config_chain.scoped` splits them off into `Configuration.pre` and `.post`): the same stages, folders (`<cfg>/pre/`, `<cfg>/post/`), identities, `--stages pre|post`, bus events and Slurm jobs. The stages keep their names.
- **`[errand] before` / `after`:** every configuration's, unless its chain has its own entry or its table sets the key. A configuration may also set `before`/`after` as keys (what its `pre`/`post` is read as).
- **`pre` and `post` are read as `before` and `after` until 2027-01-01** (`config._retired`), on `[errand]` and on a configuration, and said once a process: `heimdall: pre = [...] is now before = [...], or the chain's { before = [...] } entry (the old name is read until 2027-01-01); at …`. A table with both is refused.
- **Refused:** `{ before }` anywhere but first, `{ after }` anywhere but last; a table with other keys or both; an empty list; a chain of nothing but them; a configuration whose own table sets `before` and whose own chain has the entry; an entry naming no tool table.
- `--stages post` (or `pre`) alone on a configuration with none: refused, its hint the chain's entry.

## Decisions

- **V590** The pre and post stages' tools are written at the chain's ends, `{ before = [...] }` first and `{ after = [...] }` last, read into the same `Configuration.pre`/`.post`, so nothing planned, hashed or run moves; `[errand] before`/`after` (and a configuration's keys) carry them for several configurations; `pre`/`post` are read until 2027-01-01 (design 23 gate items 6–8). Gave up: a scope on the tool table (`once = "after"`), which hides the order; deleting the post stage, since a chain tool sees one point and a post tool every one.

## Stable pages need

- `chains`: "Something every point needs, made once" in the new form; the `{ after }` entry beside it.
- `scale`: the merge-once recipe with `{ after = ["merge"] }`.
- `stages`, `errand-file`, `programs`, `cluster`: `before`/`after`, the stage names unchanged.
