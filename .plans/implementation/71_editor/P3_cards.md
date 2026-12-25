# P3 · Cards, languages, the packer

### P3.1 All of a card's mistakes at once · S
- `cards.parse` and `cards.merge` take `found=None`, as `schema.walk` does: a refused line, a marker out of its place, a line that is no setting, a setting twice and a `reads` refusal are each added, and the rest of the card goes on.
- **Acceptance:** a card with one of each gives all, in the card's order, the first the one raised without `found`; every fixture card byte for byte as before.
- **Seam:** `cards.parse`, `cards.merge`. **Check:** `python -m pytest -q tests/core/tools/test_cards.py tests/core/tools/test_cards_tools.py tests/golden`
- **Log:**

### P3.2 The catalogue · S
`test_the_core_names_no_tool` is a gate: what is known of a tool is in its folder. So the reader is Pythia's folder's, not `core/editor/`'s, and another generator's folder can have one later.
- **`tool.toml` gets a section `[editor]`,** its one key `catalogue`: a folder below `paths.stack_dir()`. Pythia's: `"pythia8/share/Pythia8/xmldoc"`. `FOLDER_SECTIONS` and the tool contract's live words get it. It is in no identity: the golden identities hold.
- **`framework/standard/tools/pythia/catalogue.py`:** `read(folder) -> dict`: every `flag`, `mode`, `parm`, `word`, their vectors, `modeopen`, `modepick`, the `fix` forms and the `more` ones, with type, default, `min`, `max`, options and text; the version from `Version.xml`; the particles of `ParticleData.xml`, by number. Names compare without case. These files are not XML: they are read by pattern.
- **Loaded** as `render.py` is, but Heimdall's own alone: a work dir's `catalogue.py` is never run.
- **`core/editor/catalogue.py`** finds the folder whose `[card] ext` is the file's suffix, and has the child read it. The parent asks for it once a toolkit and keeps the answer, since it loads no tool folder itself.
- **Acceptance:** a small folder of the test's own, in the same form, with one of each tag; on this PC also the installed one: the count in the log beside the design's 1,835, every setting of every fixture card among them, read in under 100 ms. The second half is skipped where there is no Pythia.
- **Seam:** `catalogue.read`. **Check:** `python -m pytest -q tests/core/editor/test_catalogue.py tests/test_imports.py tests/core/tools/test_plugin_folder.py tests/golden`
- **Log:**

### P3.3 A card's findings and help · M
- `card_help.py`: 01 § Cards. The runner's refusals on their lines (in a work dir); an unknown setting with a near name, a wrong kind of value, one out of range: warnings; an `owned` setting: information. Completion of settings and options; hover, with a particle's name, and where `[card.gravity]` puts it.
- The rules are the tool folder's, a work dir's own laid over it, read in the child. No string of the module names a tool.
- **Outside a work dir:** the catalogue alone, from `initializationOptions.himinbjorg`, else `~/Himinbjorg`. No catalogue: one information line.
- A particle's lines (`23:onIfMatch`) are checked by number and by the command's name alone.
- **Acceptance:** no finding on any fixture card but the `owned` ones; each `refused` and `reads` pattern of the folder shown with the folder's words; a pattern added by a work dir's folder shown too; `pTHatMn` offers `pTHatMin`.
- **Seam:** `card_help.findings`, `.hover`, `.complete`; once over the process. **Check:** `python -m pytest -q tests/core/editor/test_card_help.py`
- **Log:**

### P3.4 Pythia's keys in `to` · XS
- In `to = { <tool> = "…" }`, for a tool whose folder, or the one it extends, has a catalogue: completion, hover, and the unknown-setting warning on the value.
- **Acceptance:** a table named `py` with `uses = "pythia"` is served; one of another tool is not.
- **Seam:** `toml_help`. **Check:** `python -m pytest -q tests/core/editor/test_toml_help.py`
- **Log:**

### P3.5 The grammars · M
- `editor/cmnd-syntax/` becomes `editor/languages/`, the package `heimdall-languages`: `.cmnd` rewritten as [04](../../design_plans/35_editor/04_Look.md) § Card grammar, its rows in that order; `.yoda` as § YODA grammar, folds by `folding.markers`; both `language-configuration.json`; the injections for `R"cmnd(` and a fenced `cmnd` block; the five snippets. No code in it.
- **Tested with VS Code's own engine:** `tests/editor/scopes.js`, run by the installed VS Code as Node (`ELECTRON_RUN_AS_NODE=1`), loads `vscode-textmate` and `vscode-oniguruma` from its `node_modules.asar`. The program is found from `code` on `PATH`; none: skipped, saying so.
- **The corpus** `tests/editor/corpus/`: a line, then its scopes. Each fixture card, each form of ED-08, half-written lines, YODA blocks of each type `core/primitives/hepfiles.py` reads.
- **Acceptance:** every line as listed; the comment a line in the grammar gives is a comment to `cards.cleaned` too, over the fixture cards.
- **Seam:** the grammar files. **Check:** `python -m pytest -q tests/editor/test_grammars.py`
- **Log:**

### P3.6 The packer · S
- `editor/build.py`, run by the base's Python: `[PACKAGE…]` makes each package's `.vsix` in Himinbjorg's `forge/editor/`: a zip with `extension.vsixmanifest`, `[Content_Types].xml` and `extension/`, times fixed, so the same sources give the same bytes. `--install` runs `code --install-extension` for `heimdall` here, and names the files and the command for the window's own machine; it says to take out an installed `local.cmnd-syntax`, which claims `.cmnd` too. `--extensions-dir` is passed on.
- `editor/packages.toml` pins the ten packages (the plan, Found: versions; the hashes are the registry's `integrity`). What is not in `forge/downloads/npm/` is fetched, its name, source and size said first; a hash that differs stops the build. `.d.ts` and `.map` files are left out, and `NOTICES.txt` holds each package's licence text.
- The three tracked `.vsix` are removed from git.
- **Acceptance:** each archive's files equal its sources, byte for byte; two builds are equal; `code --install-extension` into a scratch `--extensions-dir` and `--list-extensions` there names it; a changed byte in a tarball is refused. No test uses the network: the packages' test uses a tarball of its own.
- **Seam:** `build.pack`, `build.fetch`. **Check:** `python -m pytest -q tests/editor/test_build.py`
- **Log:**
