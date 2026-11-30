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
- **Pythia's** are `["Init:show*", "Next:*", "Print:*", "Stat:*"]`. Every key of these groups in the stack's settings index (`xmldoc/`) prints, counts or resets statistics. `Init:*` is narrowed to `Init:show*`: `Init:plugins` loads code, and `Init:reuse*` holds stored MPI fits, and both change events.

## No longer holds

- A Pythia point's identity holding its display settings (`Next:numberShowEvent`, `Init:showChangedSettings`, …).

## Decisions

## Stable pages need

- `tool-contract`: `[card] inert` in the card keys' table, beside `owned`; the card sidecar's `inert` mark.
- `identity`: what of a card an identity hashes.
- `tools-pythia`: its inert list, and why `Init:` is `Init:show*`.
