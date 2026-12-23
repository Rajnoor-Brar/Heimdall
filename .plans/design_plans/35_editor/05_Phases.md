# 05 · Phases and ledger

Built in this order, each verified before the next. Two implementation rounds: A–E, then F.

| Phase | Builds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| A · the ground | I-338: a wrong type is refused, never a crash; `schema.walk`'s `found`; `did_you_mean`'s `Near`; `overlay.read_text`; `watcher/acts.py` | the probe: no crash, every refusal placed; the fast suite as before | – | M |
| B · the service | `core/editor/`: the loop, readings, diagnostics, help in an errand | [01](01_Service.md) § Tests, but cards and lists | A | L |
| C · cards | the catalogue, card findings, hover; both TextMate grammars; `editor/build.py`: the packer (a `.vsix` is a zip) and `--install` | no warning on a fixture card; each ED-08 form scoped as listed | B | M |
| D · VS Code | the client, sidebar, hand-off, status | [02](02_VSCode.md) § Checked by. ⏸ **You use it on your own errands** | B, E5, E6 | L |
| E · the look | `build.py`'s generators equal to today's output, then the palette, icons, `SOURCES.toml` | contrast and coverage tests. ⏸ **Before and after shown to you before they replace today's** | C's packer | M |
| F · Zed | the three packages, its grammars, tasks | [03](03_Zed.md) § Checked by | C, E, E5 | M |

E needs only the packer, and may go first, taking it along, if you want the look sooner. After D and E, `docs/live/editor.md` states what holds; the guide's page waits for a crystallise.

## The audit, each item homed

| Item | Home |
|---|---|
| ED-01 the stale `.vsix` | E: built, never committed; a test compares the archive with its sources |
| ED-02 three broken links · ED-03, IN-01 coverage | E |
| ED-04 the icon build's hidden input | E: the base pinned |
| ED-05 rights | E: `SOURCES.toml`; the icon bank before anything is public |
| ED-06 the theme's metadata | E: `palette.toml`; the unreferenced `heimdall-contrast.json` removed |
| ED-07 contrast | E |
| ED-08 the card grammar | C |
| ED-09 the schema's reach | B: not associated; the service reads each kind of file by its own reader |
| ED-10 checking has effects | B: loading only, `strace`d. The docstrings of `check` and `run --plan` that say nothing is written are corrected in A |
| ED-11 ranges | A, B |
| ED-12 a Run's identity | B: the record's path |
| DG-01, DG-02, DG-03 parse, imports, paths | B |
| DG-04 configurations and quantities | B: what loading checks, and point counts |
| DG-05 chain and options | B: what loading checks. **Postponed:** what only planning finds |
| DG-06 cards | C, for Pythia. **Postponed:** the other generators |
| DG-07 plots and reports | B: what loading checks. **Postponed:** `plot_checks`, which needs a plan |
| DG-08 the machine | D: which `heimdall`, which Pythia. **Postponed:** missing packages |
| DG-09 C++ and Python includes | **Postponed:** a `compile_commands.json` from `heimdall build` is the likely way, and helps every editor |
| DG-10 data files | C: YODA's grammar and outline. **Postponed:** findings in data |
| VC-01 colour · VC-02 icons | E |
| VC-03 languages · VC-04 intelligence | B, C. **Postponed:** rename, references, semantic tokens |
| VC-05 tasks, debugging, environment | D: the hand-off takes the place of tasks. **Dropped:** a debugger, changes to the terminal's environment |
| VC-06 sidebar and status | D |
| VC-07 previews, notebooks, timeline | **Postponed:** no need shown; the console and the drawn pages serve |
| VC-08, ZD-08 AI | **Postponed:** an agent already has `heimdall context`, `explain` and `check` |
| VC-09 placement and trust · VC-10 packaging | D |
| ZD-01, ZD-02 theme, icons | F, from E's sources |
| ZD-03 to ZD-06 languages, service, tasks, environment | F. **Dropped:** a debug locator |
| ZD-07 no sidebar | F: the console |
| ZD-09 packaging · ZD-10 remote | F. **Postponed:** the registry |

At the close, what is postponed becomes one issue, I-81 rewritten, and the audit folder is deleted.
