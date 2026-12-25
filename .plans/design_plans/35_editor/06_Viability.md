# 06 · Viability check

2026-12-25, at `853692ee`. Four readers, each on one side of the plan, and a skeptic after each; the four defects were then confirmed once more by hand. The parts 01 to 05 were rewritten the same day to the answers below.

**Verdict: viable, and it should be smaller.** The service holds: a forked reading takes 21 ms, writes nothing and runs no program. What fails is around it: which Heimdall answers, which mistakes loading sees, and where an error lands. The Runs half of the sidebar, the icon copy and most of Zed cost more than they give.

## Decided by the developer, 2026-12-25

- **The binding is in the work dir's `heimdall.toml`,** a table a machine: `[machines.<host>]` with `heimdall`, `himinbjorg`, `toolkit`. In the editor it decides, and the inherited environment is ignored. In a terminal what is loaded wins, and `heimdall` says in one line when the two differ. Nothing starts in an untrusted window.
- **Why it is needed:** the plan's "`heimdall` needs no loaded environment" is true only of `~/Himinbjorg`. On this PC it is elsewhere, and `heimdall` stops with `no Python at …`.
- **Reading needs paths, acting needs the environment.** A command goes to a terminal that sources the right `gjallarhorn.sh` first, as a Slurm job's script does (`script`, `framework/core/execution/slurm.py`).
- **No `[work]` above a file: no Heimdall,** but for `.cmnd` (all its help, from a default Himinbjorg the user names once) and `.yoda` (colours, folds, outline). TOML, YAML and the rest are Heimdall's only in a work dir.
- **Guards only where the failure is silent or costly.** None for what a user does to himself and sees.

## Rework

| Part | Found | Becomes |
|---|---|---|
| 01 diagnostics | Loading accepts an unknown tool and most misspelt tool options: 116 of 135 renamed keys of `[tools.x]`. `_check_options` alone finds 105 of them | `tools.check_tables(errand)`, called by planning and the service: folder, options, card and files exist |
| 01 placing | A misspelt key is named only in the message (445 of 445), so the table's header would be marked | `HeimdallError` carries the key; about nine raises set it |
| 01 placing | A wrong reference in an imported file is said of the importing file; no fixture errand imports another | the place goes through `writers`, kept on `Errand`; an importing fixture |
| 01 positions | A third of an errand's keys are inside arrays (`points = [{…}]`), never probed | `positions.py` goes into arrays. It drives `tomllib`'s own parser, not a scanner of ours |
| 01 readings | What a reading returns, and who keeps it for hover and completion, is not said | a typed `Reading`, kept by the parent for each document |
| 01 protocol | Column encoding is not mentioned; VS Code takes UTF-16 alone | said, with whole-text sync |
| 01 Runs | Listing Runs starts `sacct` for each Slurm Run not begun, up to 60 s, against a 5 s limit | a scan that asks nothing and says `Slurm not asked` |
| 01 parent | A long-lived service keeps old code after Heimdall is edited, which is daily here | it says `Heimdall changed`, with Restart |
| 02 hand-off | A shared terminal cannot tell that a typed line is waiting | each command that acts opens its own terminal |
| 02 remote | The developer's extensions are on the remote side of a VS Code window. Themes, icons and grammars belong to the window's side | `--install` says which package goes where |
| 03 Zed | An extension cannot put a button in TOML, a language it does not own; its lenses cannot start a task | tasks |
| 04 theme | The rows "errors" and "warnings" change colours nothing reads; the dark red in use fails (3.28) and is not listed | those rows leave, `#E53935` enters. The other ratios are right |
| 04 theme | Brown operators sit beside the preprocessor's orange | operators in near-ink `#333333` |
| 04 theme | An errand's headers and keys share one colour, though it is the file read most | headers in the `types` colour |
| 04 cards | A particle and a disabled setting would look like any number and any comment; Rivet's blocks are `# BEGIN PLOT`, not `BEGIN PLOT` | a tone each; the right keyword |

## Expand

- **Help for Pythia keys written in an errand,** `to = { pythia = "MultipartonInteractions:pT0Ref" }`: the same catalogue as a card's. Five of the Demo errand's quantities are swept through such keys or a Rivet option, and nothing planned checks their spelling.
- **The plot checks that need no plan** (`validate`, `check_figures`) run after a clean load: 5 of 31 invented mistakes, about 1 ms and 6–250 ms an errand. The ledger's DG-07 is wrong that all need a plan.
- **`needs`:** completion of configuration names, and go to definition. Loading checks it already.
- **Heimdall's own warnings,** such as an unused quantity, shown on their table.
- **`heimdall check --json`:** file, line, column, message, from the service's functions. Agents and a pre-commit hook get what the editor gets. It takes the place of any AI tool here.

## Leave out

- **Most of the icon copy:** 1,258 drawings and a 17,122-line file, of which 13 definitions are ours.
- **esbuild.** The client is ten packages of plain JavaScript, 3.2 MB. Loading them unbundled is not yet tried.
- **Terminal colours in the contrast rule:** both editors correct those themselves.
- **YODA's second grammar for Zed; a language for `.plot` and `.info` outside a work dir.**
- **The steps for the old theme and the old `.vsix`:** the OS is new.

## Wait

- **A dry plan on save.** It found 10 of 31 invented mistakes, but needs the stack's environment, and six of the ten name no file. Three of them move to loading by `check_tables` and like checks. Look again once those are in.
- **Previews.** The developer's viewers cover Parquet, SQLite, CSV and PDF by file type (not tried on a real Run). The gap is `.avro` logs: most are `zstandard`, which that viewer's library does not name, and any viewer shows codes where `heimdall log` shows sentences. A Run's `Log` opens the rendered text, once I-353 is fixed.

## Defects found on the way

I-351 to I-354 in [Issues](../../Issues.md), and I-191 narrowed to what is left of it (a wrong reference in an import). I-351 comes before the service: until it is fixed, an editor that shows plot mistakes disagrees with `heimdall check`.

## The order

| Phase | Builds |
|---|---|
| 0 | I-351, I-338, I-353, I-357 (I-352 and I-354 are round 70's) |
| A | the binding; I-191; the key's place, `writers`, `check_tables`; positions; `check --json` |
| B | the service, for errands |
| C | cards, and Pythia's keys in errands. Needs Pythia built on this PC |
| D | VS Code. ⏸ used by the developer |
| E | the look, after C's packer |
| F | Zed, as answered |

## The gate (answered 2026-12-25)

1. **The sidebar:** small. Errands, the latest Runs with their pages, log and folder, Plan, Run…, the console.
2. **Icons:** Heimdall's own set first, enough by itself; an outside pack then fills in the everyday types ([04](04_Look.md) § Icons).
3. **Zed:** the theme, the icons and tasks now. Downloads are approved; rough work goes in `~/Scratch/`.
4. **`/* … */` in a card:** refused, naming the line (I-352).
5. **`include` in a card** (I-354): with the other questions of cards, in round 70, built the same day ([cards](../../../docs/live/cards.md)): Pythia's own files allowed and read early, a file of the user's refused.
6. **The window** is on another machine, over SSH; this PC holds the server side.

**Taken unless corrected:** E5 is the ten packages, 3.2 MB, from `registry.npmjs.org`. E6 is as [00](00_Plan.md) § The second gate says it. Even Better TOML stays the TOML plugin, being the one installed.

## Not checked

No editor was started and nothing was drawn. No real study was read; the 31 mistakes are invented, so they show which layer sees what, not how often. Pythia was not built here when the readers ran. Its library was by the evening, and `include` and `/* … */` were run against it (`~/Scratch/editor/include/`); the card service was not.
