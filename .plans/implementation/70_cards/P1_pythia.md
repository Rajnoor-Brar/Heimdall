# P1 · Pythia's card

### P1.1 What must lead, leads · XS
`leading` in `framework/standard/tools/pythia/tool.toml` becomes `["Tune:ee", "Tune:pp", "Vincia:Tune", "include"]`: a tune, then what a file adds to it. The comment above it says why.

- **Measured with Pythia 8.319:** `Vincia:Tune = 0` with `MultipartonInteractions:pT0Ref = 2.4` ran at 2.24 as Heimdall sorts them today, and at 2.4 with the tune first.
- **Acceptance:** each of the two stands before `Beams:eCM` and `MultipartonInteractions:pT0Ref`, from a base card and from a quantity (`to = { pythia = "include" }`, a scan over tunes).
- **Seam:** `cards.write` with the folder's own rules. **Check:** `python -m pytest -q tests/core/tools/test_cards_tools.py tests/golden`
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
- **Acceptance:** `include = common.cmnd`, `./x.cmnd` and `/abs/x.cmnd` refused; `include = tunes/ATLAS-A14-NNPDF23LO.cmnd` and `setups/AngantyrCascade.cmnd` pass and lead; a later card's `include` replaces an earlier one's, as any setting.
- **Seam, check:** as P1.2.
- **Log:**
