---
id: live-inert-keys
summary: a tool folder's [card] inert keys (Pythia's display settings) stay in the card and out of the identity; a prepare dir's path hashes as {prepared}
affects: identity, tool-contract, tools-pythia
issue: I-201
---

# Inert card keys, and `{prepared}` as a token (live)

## Now holds

- **`tool.toml [card] inert`**, beside `owned`: fnmatch patterns on a setting's key, read as the tool reads a key (case and spaces aside, `cards.inert`). Inert settings only show or count.
  - The written card keeps them. The identity's card leaves them out (`cards.identity_lines`), so a change to one moves no identity and no seed.
  - The sidecar (`cards/<tag>.json`) marks one `"inert": true`, and `--plan --card <tag>` shows it `(inert: not in the identity)`.
  - Refused when the folder loads: `inert` in a folder whose card style is not `append` (the runner parses no other card), and a key both `owned` and inert.
- **Pythia's** are `["Init:show*", "Next:*", "Print:*", "Stat:*"]`. Every key of these groups in the stack's settings index (`xmldoc/`) prints, counts or resets statistics. `Init:*` is narrowed to `Init:show*`: `Init:plugins` loads code, and `Init:reuse*` holds stored MPI fits, and both change events. App_Pythia calls `stat()` once, after its sidecar's counts and cross-section are read, so no `Stat:` or `Print:` key changes the YODA or the sidecar.
- **A prepare step's `.cache/` folder hashes as a token** (`tools._portable_parts`): `{prepared}` in its own step's parts, `{prepared:<tag>}` in another step's (an `exec` probe listing Herwig's `point.run` reads `{prepared:herwig}/point.run`). The folder's hash stays in the step's `prepare` part. So a moved work dir, another checkout or another cache root keeps every identity, and two clones' library entries pool.

## No longer holds

- A Pythia point's identity holding its display settings (`Next:numberShowEvent`, `Init:showChangedSettings`, …).
- A Sherpa, Herwig or MadGraph point's identity holding its absolute `.cache/` path (I-135).

## Decisions

- **V460** Inert keys stay in the card and out of the identity: a tool folder declares them (`[card] inert`, the append style's alone), since only it knows which of its keys only show or count (Q12, Q13). Pythia's `Init:` group is `Init:show*`: `Init:plugins` and `Init:reuse*` change events.
- **V461** A prepare step's `.cache/` path hashes as `{prepared}`, and as `{prepared:<tag>}` in another step's parts (the developer's answer, 2026-11-30), with the inert keys in one identity change (I-135).

## Stable pages need

- `tool-contract`: `[card] inert` in the card keys' table, beside `owned`; the card sidecar's `inert` mark.
- `identity`: what of a card an identity hashes.
- `tools-pythia`: its inert list, and why `Init:` is `Init:show*`.
