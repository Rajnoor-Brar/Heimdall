---
id: live-cards
summary: cards: where each line of a card stands and why
affects: tool-contract, tools-pythia, failures
issue: I-356
---

# Cards: what goes where

## Now holds

- **Gravity.** Settings that commute are written by gravity, then by name: lower comes earlier, and 0 is where a setting with none stands. It is `cards.Entry.gravity`, given in `cards.merge`.
- **A tool's own gravities:** `[card.gravity]` in its `tool.toml`, a table `"<setting>" = <integer>`, case and spaces aside. It holds wherever the setting is written: a base card, `settings` or a quantity. A script's base is kept as written; there it orders the point's lines alone. A work dir's `tools/<tool>/tool.toml` with `extends` adds to Heimdall's list or changes it, key by key.
- **Pythia's list:** `Init:plugins`, `Tune:pp`, `Tune:ee`, `Vincia:Tune`, `include`, in that order, before every other setting. Each changes other settings when it is read. When Pythia's release changes, the list is read again against its `Settings.cc`.

- **Lines a tool's folder refuses:** `[card] refused`, a list of `{ pattern, why, hint }`, asked of a base card's lines as written, of `settings` and of quantities. The refusal names the card and the line. Pythia's: a line beginning `/*` or `*/`, `Main:subrun`, and a `{` not closed on its line. Each changed what Pythia made of the lines after it, without a word.
- **Settings that read a file:** `[card] reads`, a setting = the places its tool's own files are in. A value that begins with none of them is refused wherever it is written, naming `card = [ … ]`, which joins the user's own files and sees them change. Pythia's: `include`, for `tunes/…` and `setups/…`.

## No longer holds

- `[card] leading`: refused, naming `[card.gravity]`.
- `Tune:ee` written before `Tune:pp`: Pythia then lost the `ee` tune, since `Tune:pp` sets one too. `Vincia:Tune` and `include` sorted by name: they reset what stood above them.

## Decisions

- **V772** One rule, gravity, in place of a list of leading keys: a leading key was a gravity without a number. Gave up: `leading`.
- **V773** A gravity is in no identity by itself. It moves a card's lines, and the card is hashed: one that moves nothing reruns nothing.

- **V774** What Heimdall knows of a tool's lines is said in the tool's folder, as patterns, and the core names no tool. A folder's `refused` replaces the list of the one it extends, as any list does.
- **V775** Pythia's own files may be included, since they come with the Pythia whose binary the identity hashes; a user's may not, since the identity would hold its name alone.

## Stable pages need

- `tool-contract`: `[card.gravity]` in place of `leading`; `refused` and `reads`. `failures`: their refusals. `tools-pythia`: the card's order, and reading the list again with a new Pythia.
