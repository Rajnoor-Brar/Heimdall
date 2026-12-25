# 04 · Languages and look

## Card grammar (`.cmnd`)

Written from the runner's rules ([pythia/tool.toml](../../../framework/standard/tools/pythia/tool.toml)): Pythia reads a line only when it starts with a letter or a digit, and ` !` ends a value.

| Text | Scope | Theme role |
|---|---|---|
| a line starting with anything else (`!`, `#`, …) | `comment.line.cmnd` | comment |
| a commented-out setting, `! Beams:eA = 5` | `comment.line.disabled.cmnd` | a second muted tone (every comment is italic already) |
| `Beams` · `:` · `eA` | `entity.name.namespace` · `punctuation.separator` · `variable.parameter` | namespace · operator · parameter |
| `23` in `23:onIfMatch` | `constant.numeric.particle.cmnd` | enum member (every number is bold already) |
| `=` | `keyword.operator.assignment.cmnd` | operator |
| a line with no `=`, a `/*` or `*/` line | `invalid.illegal.cmnd` | invalid |
| `onIfMatch` | `support.function.particle.cmnd` | function |
| `on`, `off`, `yes`, `no`, `ok`, `true`, `false` | `constant.language.boolean.cmnd` | type |
| numbers, and lists `{1, 2}` or `1, 2` | `constant.numeric.cmnd` | number |
| any other value | `string.unquoted.cmnd` | string |
| ` ! …` after any value | `comment.line.trailing.cmnd` | comment |

The `/*` row comes before the comment row, which would take it too.

`language-configuration.json` ships this time: `!` toggles a comment. The grammar also colours a C++ raw string tagged `R"cmnd(`, and a fenced `cmnd` block in Markdown; no other string is touched.

## YODA grammar (`.yoda`)

`BEGIN`/`END` lines: the keyword, the type (`HISTO1D`), the version, the path as a string. Header keys, `---`, `#` column lines, numbers and `nan`. Each block folds, by `folding.markers` in the language package, which needs no code. The outline does need code: it is the `heimdall` extension's ([02](02_VSCode.md) § Starting). `.yoda.gz` and `.yoda.h5` get an icon alone.

`.plot` and `.info` belong to other programs too, so they get no language. `.in`, `.sin` and `.mg5` get no language: `.in` belongs to too many programs.

**Snippets,** five, their values placeholders and never physics: an errand, a configuration, a quantity, a tool, a card's beam block.

**The corpus** is `tests/editor/corpus/`: each fixture card, the forms of ED-08, half-written lines, and YODA blocks of each type `hepfiles.py` reads. Each line lists its scopes.

## Theme

`editor/theme/palette.toml` is the one source; `editor/build.py` writes the VS Code and the Zed themes. First it reproduces today's two JSON files exactly; then the colours change. The build stops on a colour nothing reads: there are eight.

**The rule:** a colour that carries text, brackets included (`editorBracketHighlight.*`), has at least 4.5:1 on the editor's ground *and* on the current line's; decoration (guides, borders) is exempt. A test measures every pair. The sidebar's ground lies between the two, so it needs no test.

| Role | Light now | becomes | Dark now | becomes |
|---|---|---|---|---|
| comments | `#777777` 4.04 | `#6F6F6F` 4.53 | `#676E95` 2.80 | `#8C92B0` 4.53 |
| documentation tags | passes | – | `#7070A0` 2.98 | `#9090B5` 4.52 |
| operators | `#E28512` 2.49 | `#333333` 11.4 | passes | – |
| preprocessor | `#D75C1E` 3.48 | `#B84F1A` 4.54 | passes | – |
| strings | `#E60026` 4.31 | `#DE0025` 4.58 | passes | – |
| types | `#D71868` 4.48 | `#D51867` 4.55 | passes | – |
| errors and invalid text, an unexpected bracket | passes | – | `#E53935` 3.28 | `#EC6B68` 4.54 |
| commas, colons, semicolons | passes | – | `#888888` 3.91 | `#939393` 4.52 |
| the fourth bracket | `#E59F2E` 2.03 | `#976513` 4.52 | passes | – |

The ratios are the lower of the two grounds. Each replacement keeps the hue and moves the lightness alone, by the least that passes, but for operators: amber darkened is brown, which sits on the preprocessor's orange, so they turn near-ink. It is the largest change, and yours to see first (⏸ in [05](05_Phases.md), phase E). Punctuation and invalid text get palette entries of their own: today they share theirs with status-bar grounds, which keep their colour, since white on a lighter one would read worse. Git's and the faint roles follow the same rule at the build. The terminal's do not: both editors correct those themselves.

**An errand's own look:** headers `[tools.x]` take the `types` colour and keys stay blue. Today both are blue, since the theme names scopes the TOML grammar does not have.

I-330 is the same question for the console's own themes. It is not decided here.

## Icons

**Decided 2026-12-25:** Heimdall's own set first, enough by itself for a work dir; then an outside pack fills in the everyday file types. One icon theme is active at a time in VS Code and they do not stack, so filling in is done by the build, into ours.

`editor/icons/icons.toml` maps names to glyphs; `build.py` writes both editors' themes and stops on a name with no drawing, a drawing with no source line, or a canonical folder or file with no entry. It takes those names from the code that owns them.

**Step 1, ours, needing no other pack.** 16×16, one stroke weight, two tones, a light and a dark form; each folder closed and open.

| Glyph | For |
|---|---|
| file, folder | anything not named here |
| work dir | `heimdall.toml` |
| tool | `tool.toml` |
| settings | `machine.toml`, `recipes.toml`, `workdirs.toml`, `datasets.toml`, other `.toml` |
| card | `.cmnd`, `.sin`, `.mg5`, `.herwig.in`, `.sherpa.yaml` |
| histogram | `.yoda`; with a corner mark, `.yoda.gz` and `.yoda.h5`; `.root` |
| analysis | `.info`, `.plot` |
| events | `.hepmc`, `.lhe` |
| provenance | `provenance.json`, `identity.json`, `point.toml`, `.complete` |
| log, data | `.avro`, `.jsonl`; `.parquet`, `.db`, `.csv`, `.json` |
| code, page | `.cc`, `.hh`, `.py`, `.sh`; `.pdf`, `.png`, `.html`, `.tex`, `.md` |
| folder: errands, records, results, points, cards, modules, tools, datasets, reports, logs, sites, build | `configs`; `records`; `results`, `statistics`, `compare`; `points`; `cards`; `modules`; `tools`; `datasets`; `reports`; `logs`, `live`, `asks`, `run`, `runs`; `sites`, `inbox`; `build`, `build-images`, `forge`, `stack`, `stacks`, `base`, `.cache` |

**Step 2, the gaps.** Material Icon Theme's drawings (MIT), pinned by version and hash, copied for the types listed in `icons.toml` and no others: the languages the developer opens. Today's copy holds 1,258. Zed needs no such step: it falls back to its own icons.

**An errand file keeps TOML's icon.** Its name is the user's, and an icon theme sees names alone; the sidebar shows what it is.

## Licences

- Heimdall's own code, palette and drawings are under the repository's GPL-3.0 (E3). The icons' manifest, which says MIT, is corrected; what is copied from Material keeps its MIT notice.
- `editor/icons/SOURCES.toml` gives each outside drawing its origin, author, licence and address, and each package ships the notices of what it holds.
- `editor/icon-bank/` ships in no package. Its nine Vecteezy files and its SVG Repo ones have no recorded terms, and I have not checked them. "Free to use" can still forbid passing the file on, so **before the repository or a package is public**, each gets a source line or leaves.
- The ROOT and Pythia logos in the bank are those projects' marks, and are not used as our icons.
