# 04 · Languages and look

## Card grammar (`.cmnd`)

Written from the runner's rules ([pythia/tool.toml](../../../framework/standard/tools/pythia/tool.toml)): Pythia reads a line only when it starts with a letter or a digit, and ` !` ends a value.

| Text | Scope | Theme role |
|---|---|---|
| a line starting with anything else (`!`, `#`, …) | `comment.line.cmnd` | comment |
| a commented-out setting, `! Beams:eA = 5` | `comment.line.disabled.cmnd` | comment, italic |
| `Beams` · `:` · `eA` | `entity.name.namespace` · `punctuation.separator` · `variable.parameter` | namespace · operator · parameter |
| `23` in `23:onIfMatch` | `constant.numeric.particle.cmnd` | number, bold |
| `onIfMatch` | `support.function.particle.cmnd` | function |
| `on`, `off`, `yes`, `no`, `true`, `false` | `constant.language.boolean.cmnd` | type |
| numbers, and lists `{1, 2}` | `constant.numeric.cmnd` | number |
| any other value | `string.unquoted.cmnd` | string |
| ` ! …` after any value | `comment.line.trailing.cmnd` | comment |

`language-configuration.json` ships this time: `!` toggles a comment. The grammar also colours a C++ raw string tagged `R"cmnd(`, and a fenced `cmnd` block in Markdown; no other string is touched.

## YODA grammar (`.yoda`)

`BEGIN`/`END` lines: the keyword, the type (`HISTO1D`), the version, the path as a string. Header keys, `---`, `#` column lines, numbers and `nan`. Each block folds, and is a symbol in the outline by its path. `.yoda.gz` and `.yoda.h5` get an icon alone.

Rivet's `.plot` gets the same treatment (`BEGIN PLOT <path>`, `key=value`), `.info` is YAML, and `.sbatch` is shell. `.in`, `.sin` and `.mg5` get no language: `.in` belongs to too many programs.

**Snippets,** five, their values placeholders and never physics: an errand, a configuration, a quantity, a tool, a card's beam block.

**The corpus** is `tests/editor/corpus/`: each fixture card, the forms of ED-08, half-written lines, and YODA blocks of each type `hepfiles.py` reads. Each line lists its scopes.

## Theme

`editor/theme/palette.toml` is the one source; `editor/build.py` writes the VS Code and the Zed themes. First it reproduces today's two JSON files exactly; then the colours change.

**The rule:** a colour that carries text has at least 4.5:1 on the editor's ground *and* on the current line's; decoration (guides, borders) is exempt. A test measures every pair.

| Role | Light now | becomes | Dark now | becomes |
|---|---|---|---|---|
| comments | `#777777` 4.04 | `#6F6F6F` 4.53 | `#676E95` 2.80 | `#8C92B0` 4.53 |
| documentation tags | passes | – | `#7070A0` 2.98 | `#9090B5` 4.52 |
| operators | `#E28512` 2.49 | `#A25F0D` 4.53 | passes | – |
| preprocessor | `#D75C1E` 3.48 | `#B84F1A` 4.54 | passes | – |
| strings | `#E60026` 4.31 | `#DE0025` 4.58 | passes | – |
| types | `#D71868` 4.48 | `#D51867` 4.55 | passes | – |
| errors | passes | – | `#EF5350` 3.98 | `#F16865` 4.57 |
| warnings | `#ED9121` 2.18 | `#A25F0D` 4.53 | passes | – |

The ratios are the lower of the two grounds. Each replacement keeps the hue and moves the lightness alone, by the least that passes. Operators and warnings in the light theme turn from amber to brown: the largest change, and yours to see first (⏸ below). The terminal, git and faint text roles follow the same rule at the build.

I-330 is the same question for the console's own themes. It is not decided here.

## Icons

`editor/icons/icons.toml` maps names to glyphs; `build.py` writes both editors' themes and stops on a name with no drawing, a drawing with no source line, or a canonical folder with no entry (IN-01).

- **The base** is Material Icon Theme, pinned: its `material-icons.json` and licence are kept beside its drawings, with its version and hash. The version is found by comparing drawings with the installed 5.41.0.
- **Broken today:** `macros`, `macro` and `root_macros` name `folder-script`; the drawing is `folder-scripts`.

**New drawings,** ours, 16×16, one stroke weight, two tones:

| Glyph | For |
|---|---|
| work dir | `heimdall.toml` |
| tool | `tool.toml` |
| card | `.sin`, `.mg5` |
| histogram | `.yoda`; with a corner mark, `.yoda.gz` and `.yoda.h5` |
| analysis | `.info`, `.plot` |
| provenance | `provenance.json`, `identity.json`, `point.toml` |
| folder: errands, records, results, points, sites | `configs`; `records`; `results`; `points`; `sites` and `inbox` |

**Material's own, now mapped:** `modules` `folder-src`; `datasets` `folder-database`; `reports` `folder-docs`; `build` `folder-dist`; `cards` `folder-config`; `logs`, `live` and `asks` `folder-log`; `runs` `folder-queue`; `archives` `folder-archive`; `images`, `build-images` `folder-container`; `forge`, `.cache` `folder-temp`; `stack`, `stacks`, `base`, `toolkits` `folder-packages`; `machine.toml`, `recipes.toml`, `workdirs.toml` `settings`; `datasets.toml` `database`; `.complete` `certificate`; `.sif` and `.avsc` by their kind; `.in` `settings` and `.dat` `table`, in place of the two wrong ones.

The folder glyphs `paint`, `monitor`, `record` and `probe` leave: those folders are gone.

**An errand file keeps TOML's icon.** Its name is the user's, and an icon theme sees names alone; the sidebar shows what it is.

## Licences

- Heimdall's own code, palette and drawings are under the repository's GPL-3.0 (E3). The icons' manifest, which says MIT, is corrected.
- `editor/icons/SOURCES.toml` gives each outside drawing its origin, author, licence and address, and each package ships the notices of what it holds.
- `editor/icon-bank/` ships in no package. Its nine Vecteezy files and its SVG Repo ones have no recorded terms, and I have not checked them. "Free to use" can still forbid passing the file on, so **before the repository or a package is public**, each gets a source line or leaves.
- The ROOT and Pythia logos in the bank are those projects' marks, and are not used as our icons.
