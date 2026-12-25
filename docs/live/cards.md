---
id: live-cards
summary: cards: where each line of a card stands and why
affects: tool-contract, tools-pythia
issue: I-356
---

# Cards: what goes where

## Now holds

- **Gravity.** Settings that commute are written by gravity, then by name: lower comes earlier, and 0 is where a setting with none stands. It is `cards.Entry.gravity`, given in `cards.merge`.
- **A tool's own gravities:** `[card.gravity]` in its `tool.toml`, a table `"<setting>" = <integer>`, case and spaces aside. It holds wherever the setting is written: a base card, `settings` or a quantity. A script's base is kept as written; there it orders the point's lines alone. A work dir's `tools/<tool>/tool.toml` with `extends` adds to Heimdall's list or changes it, key by key.
- **Pythia's list:** `Init:plugins`, `Tune:pp`, `Tune:ee`, `Vincia:Tune`, `include`, in that order, before every other setting. Each changes other settings when it is read. When Pythia's release changes, the list is read again against its `Settings.cc`.

## No longer holds

- `[card] leading`: refused, naming `[card.gravity]`.
- `Tune:ee` written before `Tune:pp`: Pythia then lost the `ee` tune, since `Tune:pp` sets one too. `Vincia:Tune` and `include` sorted by name: they reset what stood above them.

## Decisions

- **V772** One rule, gravity, in place of a list of leading keys: a leading key was a gravity without a number. Gave up: `leading`.
- **V773** A gravity is in no identity by itself. It moves a card's lines, and the card is hashed: one that moves nothing reruns nothing.

## Stable pages need

- `tool-contract`: `[card.gravity]` in place of `leading`. `tools-pythia`: the card's order, and reading the list again with a new Pythia.
