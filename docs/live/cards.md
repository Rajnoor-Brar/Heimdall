---
id: live-cards
summary: cards: where each line of a card stands and why
affects: errand-file, sweeps, chains, tool-contract, tools-herwig, tools-pythia, tools-whizard, failures
issue: I-356
---

# Cards: what goes where

## Now holds

- **Gravity.** Settings that commute are written by gravity, then by name: lower comes earlier, and 0 is where a setting with none stands. It is `cards.Entry.gravity`, filled in by `cards.merge`: the quantity's own, else the tool's, else 0.
- **A quantity's gravity:** `gravity = -1` in `[quantities.<q>]`, or `gravity = { madgraph = 2, pythia = 0 }`, by a tool table's name or its folder's, the table's winning. A 0 given stands over the tool's own. What a table leaves out is the tool's. A compound quantity's goes to every field.
- **What it orders:** a Pythia card's settings, and after them each particle's lines, which keep their written order but for it; in a script (Herwig, Delphes) the point's lines, never the base; in a rendered card (Sherpa, MadGraph, Whizard) the values handed to `render.py`. The footer and the seed keep their place.
- **Refused:** a gravity that is no integer, one for a name that is no tool, and one on a quantity that writes no card line in any tool table (a flag, an analysis option, a config key, a seed, the quantity that chooses the tool), or on `events` or `threads`, whose lines the runner writes.
- **A tool's own gravities:** `[card.gravity]` in its `tool.toml`, a table `"<setting>" = <integer>`, case and spaces aside. It holds wherever the setting is written: a base card, `settings` or a quantity. A script's base is kept as written; there it orders the point's lines alone. A work dir's `tools/<tool>/tool.toml` with `extends` adds to Heimdall's list or changes it, key by key.
- **Pythia's list:** `Init:plugins`, `Tune:pp`, `Tune:ee`, `Vincia:Tune`, `include`, in that order, before every other setting. Each changes other settings when it is read. When Pythia's release changes, the list is read again against its `Settings.cc`.
- **Lines a tool's folder refuses:** `[card] refused`, a list of `{ pattern, why, hint }`, asked of a base card's lines as written, of `settings` and of quantities. The refusal names the card and the line. Pythia's: a `::` in a setting's name, which Pythia reads as `:`; a line beginning `/*` or `*/`; `Main:subrun`; and a `{` not closed on its line. Each changed what Pythia made of the lines after it, without a word.
- **Settings that read a file:** `[card] reads`, a setting = the places its tool's own files are in. A value that begins with none of them is refused wherever it is written, naming `card = [ … ]`, which joins the user's own files and sees them change. Pythia's: `include`, for `tunes/…` and `setups/…`.
- **A key of `[card]` that would not be read is refused** with the folder: `reads` or `group` in a card that is not `append` and `free`, `refused` in one that is not `append`, `[card.gravity]` in a folder with no card.
- **A card as a point:** `to = { "pythia/card" = true }`, each value a card's name or a list of names. A point reads its table's cards, then its own, in the order written; several quantities' cards by gravity, then name. A later card wins in Pythia, is laid over in Sherpa, comes after in a script. Whizard takes one card, so there the table has none. Each point's identity holds its own card's lines: an edit of one moves that point alone. An imported quantity's bare names stay beside the file that wrote them, as a table's cards do, and a `fixed` that names one there follows it. Refused: a value that is no name (naming the row), `format`, a key for the same tool beside it, a tool with no card.
- **What a Run records of its cards:** `configs/<tag>.base.<ext>` holds the table's own cards alone (none, no file); a point's own are in its `point.toml`, `[writes.<tag>] cards`, by name and sha256, which `heimdall diff` compares; `base_cards` is every point's, a second file of one name under its path.
- **The Run's number:** a varied card is a point's own value, so its edit reruns that point in its Run. A fixed one's text is in the baseline (`fixed_cards`), so its edit takes a new number, and its name is not.
- **The marker.** A comment `# heimdall: settings` in a script's base card is where the point's lines go, in place of after the bases; the footer and the seed still come last. Refused, naming the line: two in one tool's cards; one inside `{ … }`; one in a card that is sorted (Pythia) or that a folder renders; and a line below it that sets a key the point sets too, since the later value wins. A name with no `/` first may be the end of the point's (`cd /Herwig/Generators`, then `set EventGenerator:X`), and is refused as that.
- **Whizard's base card** may not set a name that a quantity or a setting of the point sets too: Whizard runs the base last, so its value would win. Several on a line, and one in an `if` or a `scan`, are seen too. The refusal names the line and both.
- **Several cards in one table:** `card = ["common.cmnd", "mine.cmnd"]` joins them in the order written, the later winning. The order may change the final card, and then the identity; when it does not, nothing reruns.

## No longer holds

- That a scan over cards needs a tool table per card and a quantity that chooses the table: one table and a quantity over its cards do it. The longer way still works, and is for setups that differ in more than a card.
- A Whizard base card that set a quantity's name: its value replaced the point's without a word.
- `[card] leading`: refused, naming `[card.gravity]`.
- `Tune:ee` written before `Tune:pp`: Pythia then lost the `ee` tune, since `Tune:pp` sets one too. `Vincia:Tune` and `include` sorted by name: they reset what stood above them.

## Decisions

- **V772** One rule, gravity, in place of a list of leading keys: a leading key was a gravity without a number. Gave up: `leading`.
- **V773** A gravity is in no identity by itself. It moves a card's lines, and the card is hashed: one that moves nothing reruns nothing.
- **V774** What Heimdall knows of a tool's lines is said in the tool's folder, as patterns, and the core names no tool. A folder's `refused` replaces the list of the one it extends, as any list does.
- **V775** Pythia's own files may be included, since they come with the Pythia whose binary the identity hashes; a user's may not, since the identity would hold its name alone.
- **V776** An errand's gravity stands over the tool's, a 0 too: the tool's is what Heimdall knows, and a study may know better. Built-ins and `[tools.x].settings` take the tool's alone.
- **V777** The point's lines go after a script's bases unless a marker says where: a script's own order is its author's, and only they know which of its commands must see the point's values.
- **V778** A card is a quantity's value, given by the target that a seed has (`"<tool>/seed"`), so sweeps, sums, `fixed` and `--points` take it as any other. Gave up: a key of its own in `[tools.x]`, which none of them would know.

## Stable pages need

- `errand-file`: `[quantities.<q>].gravity`; `to = { "<tool>/card" = true }`. `sweeps`: a scan over cards. `chains`: setups of one tool, now shorter.
- `tools-herwig`: the marker.
- `tool-contract`: `[card.gravity]` in place of `leading`; `refused` and `reads`; the marker; a `render.py` is handed its settings in gravity order, to keep if its format is read top to bottom. `failures`: the new refusals. `tools-whizard`: what its base card may not set. `tools-pythia`: the card's order, and reading the list again with a new Pythia.
