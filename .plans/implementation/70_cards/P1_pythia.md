# P1 · Pythia's card

### P1.1 A tool's own gravities · S
A table of `tool.toml` says where the settings Heimdall knows stand, wherever they are written: a base card, `settings` or a quantity. It takes the place of `leading`:

```toml
[card.gravity]                       # pythia: what resets other settings when read goes first
"Tune:*"      = -100
"Vincia:Tune" = -100
"include"     = -90                  # after a tune: a file adds to it
```

- **Names** are read as `inert`'s: patterns, case and spaces aside. An exact name wins over a pattern, else the first that fits. What no entry names is 0. An integer each, or the folder is refused.
- **A user's own** go in the work dir's `tools/pythia/tool.toml`, `extends = "pythia"`, which is laid over Heimdall's key by key already (`tools_folders._laid`).
- **`leading` is refused** in a folder, naming `[card.gravity]`. Only Pythia's folder and `test_cards.py`'s rules have it; Himinbjorg's `tools/` on this PC has none.
- **`cards.Entry` gets `gravity`,** last, 0: given by the folder's table in `cards.merge`, so every source is served in one place. `cards.final` sorts a free card by (gravity, name); particles as P2.2 says.
- **Only what was tried goes in the shipped table.** Measured with Pythia 8.319: `Vincia:Tune = 0` with `MultipartonInteractions:pT0Ref = 2.4` ran at 2.24 as sorted today, at 2.4 with the tune first.
- **Acceptance:** each of the three stands before `Beams:eCM`, from a base card and from a quantity (`to = { pythia = "include" }`, a scan over tunes); a work dir's entry moves a base card's line that no quantity names; every fixture card byte for byte.
- **Seam:** `cards.write` with the folder's own rules. **Check:** `python -m pytest -q tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py tests/core/tools/test_tool_packages.py tests/core/tools/test_plugin_folder.py tests/golden`
- **Log:**

### P1.2 A block comment is refused · S
A new key of `[card]`, read in `cards.parse` before the comments go:

```toml
refused = { pattern = '^\s*(/\*|\*/)', why = "a /* … */ block is not read the same way by Pythia and Heimdall", hint = "put ! before each line of it" }
```

- **Refusal:** `why`, `where = <card>:<line>`, `hint`. `tools_folders.FOLDER_SECTIONS` gets the key; a pattern that is no regex is refused with the folder.
- **Acceptance:** `/*`, `/* text`, `*/` and `*/ text` are each refused with their line; `! /* text` and a value holding `/*` are not.
- **Seam:** `cards.parse`; once through `--plan` on a scratch errand. **Check:** `python -m pytest -q tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py tests/core/tools/test_tool_packages.py`
- **Log:**

### P1.3 A file Heimdall cannot see is refused · S
A new key of `[card]`: `reads = { include = ["tunes/", "setups/"] }`: a setting that reads another file, and the places its own files are in.

- **Rule:** in `cards.merge`, so a base card, `settings` and a quantity all obey: a value that begins with none of these is refused. `where` is the line's origin, the hint `card = ["common.cmnd", "mine.cmnd"] in [tools.<tag>] joins your own files in that order, the later winning, and sees when they change`.
- **Why Pythia's own may pass:** they come with the Pythia that App_Pythia is built with, and its binary is in the identity.
- **Acceptance:** `include = common.cmnd`, `./x.cmnd` and `/abs/x.cmnd` refused; `include = tunes/ATLAS-A14-NNPDF23LO.cmnd` and `setups/AngantyrCascade.cmnd` pass and stand early; a later card's `include` replaces an earlier one's, as any setting.
- **Seam, check:** as P1.2.
- **Log:**
