# P1 · Pythia's card

### P1.1 A tool's own gravities · S
A table of `tool.toml` says where the settings Heimdall knows stand, wherever they are written: a base card, `settings` or a quantity. It takes the place of `leading`:

```toml
[card.gravity]                       # pythia 8.319: what changes other settings when read, in the order it must be
"Init:plugins" = -110                # registers a plugin's own settings
"Tune:pp"      = -100                # sets an ee tune too, so before Tune:ee
"Tune:ee"      = -95
"Vincia:Tune"  = -90
"include"      = -80                 # after a tune: a file adds to it
```

- **Where the list is from:** Pythia's manual (`Tunes.xml`, `SettingsScheme.xml`) and `Settings.cc`, where a setting that acts when read is named: these five, `Main:subrun` (refused, P1.2) and `Print:quiet` (display alone, left at 0). Each of the five was run on 2026-12-25:

| Setting | Too late, or in the wrong order | In this order |
|---|---|---|
| `Init:plugins` | `MBRecon:mode` before it is refused by Pythia | read |
| `Tune:ee = 1` with `Tune:pp = 14` | `ee` first, as Heimdall writes today: `StringZ:aLund` 0.68, the `ee` tune lost | 0.30 |
| `Vincia:Tune = 0` | `pT0Ref` 2.24, the card's 2.4 lost | 2.4 |
| `include` | `Beams:eCM` 5000, the card's 200 lost | 200 |

- **Another Pythia:** the list is read again against its `Settings.cc` when the recipe's version changes; Pythia's tool page says so.
- **Names** are whole, case and spaces aside. What the table does not name is 0. An integer each, or the folder is refused.
- **A user's own** go in the work dir's `tools/pythia/tool.toml`, `extends = "pythia"`, which is laid over Heimdall's key by key already (`tools_folders._laid`).
- **`leading` is refused** in a folder, naming `[card.gravity]`. Only Pythia's folder and `test_cards.py`'s rules have it; Himinbjorg's `tools/` on this PC has none.
- **`cards.Entry` gets `gravity`,** last, 0: given by the folder's table in `cards.merge`, so every source is served in one place. `cards.final` sorts a free card by (gravity, name); particles as P2.2 says.
- **Acceptance:** the four rows above, as final cards; each of the five stands before `Beams:eCM`, from a base card and from a quantity (`to = { pythia = "include" }`, a scan over tunes); a work dir's entry moves a base card's line that no quantity names; every fixture card byte for byte.
- **Seam:** `cards.write` with the folder's own rules. **Check:** `python -m pytest -q tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py tests/core/tools/test_tool_packages.py tests/core/tools/test_plugin_folder.py tests/golden`
- **Log:** 2026-12-25, done. Its seven tests failed on the old code. Every fixture card and identity as before (`golden_diff.py`: anything else 0). The work dir's own list is tested in `test_tool_path.py`, where such folders are.

### P1.2 Lines that would drop others are refused · S
A new key of `[card]`, a list. A base card's lines are read before the comments go; a line of `settings` or a quantity is read too:

```toml
refused = [
  { pattern = '^\s*(/\*|\*/)', why = "a /* … */ block is not read the same way by Pythia and Heimdall", hint = "put ! before each line of it" },
  { pattern = '(?i)^\s*Main:subrun\b', why = "Pythia skips every line after Main:subrun, and Heimdall sorts lines after it", hint = "a card a run: make them a quantity's cards" },
  { pattern = '^[^!]*\{[^}]*$', why = "a value in { } goes on over the next lines, and Heimdall sorts lines", hint = "put the whole { … } on one line" },
]
```

- **Refusal:** `why`, `where = <card>:<line>`, `hint`. `tools_folders.FOLDER_SECTIONS` gets the key; a pattern that is no regex is refused with the folder.
- **`Main:subrun`, run on 2026-12-25:** `Main:subrun = 1` before `MultipartonInteractions:pT0Ref = 2.4` ran at the default 2.28, without a word.
- **A value over several lines, run on 2026-12-25:** `HeavyIon:SigFitDefPar = {1.0,2.0`, then `}` on its own line, then `MultipartonInteractions:pT0Ref = 2.4`. Pythia alone ran at 2.4. Heimdall drops the `}` line, so the open brace swallows the next setting: 2.28, without a word.
- **Acceptance:** a `{` not closed on its line is refused, `{1.0,2.0}` and `! {` are not; `Main:subrun = 1` is refused from a card, `settings` and a quantity; `/*`, `/* text`, `*/` and `*/ text` are each refused with their line; `! /* text` and a value holding `/*` are not.
- **Seam:** `cards.parse`; once through `--plan` on a scratch errand. **Check:** `python -m pytest -q tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py tests/core/tools/test_tool_packages.py`
- **Log:** 2026-12-25, done, in one commit with P1.3 (both are what `cards.py` refuses of a line). The pattern for a `{` begins at a letter or a digit, so a comment such as `# a set {` is read (Notes N2).

### P1.3 A file Heimdall cannot see is refused · S
A new key of `[card]`: `reads = { include = ["tunes/", "setups/"] }`: a setting that reads another file, and the places its own files are in.

- **Rule:** in `cards.merge`, so a base card, `settings` and a quantity all obey: a value that begins with none of these is refused. `where` is the line's origin, the hint `card = ["common.cmnd", "mine.cmnd"] in [tools.<tag>] joins your own files in that order, the later winning, and sees when they change`.
- **Why Pythia's own may pass:** they come with the Pythia that App_Pythia is built with, and its binary is in the identity.
- **Acceptance:** `include = common.cmnd`, `./x.cmnd` and `/abs/x.cmnd` refused; `include = tunes/ATLAS-A14-NNPDF23LO.cmnd` and `setups/AngantyrCascade.cmnd` pass and stand early; a later card's `include` replaces an earlier one's, as any setting.
- **Seam, check:** as P1.2.
- **Log:** 2026-12-25, done with P1.2. `cards.merge` takes the table's name for the hint. No fixture card is refused.
