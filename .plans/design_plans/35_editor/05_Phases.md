# 05 · Phases and ledger

Built in this order, each verified before the next. Two implementation rounds: 0 to D, then E and F, which need nothing of the first and may go before it.

| Phase | Builds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 · defects | I-351 `check` runs the plot checks; I-338, a wrong type; I-353, a log's path. Cards (I-352, I-354) were round 70's: [cards](../../../docs/live/cards.md) | each issue's own test | – | S |
| A · the ground | the binding in `heimdall.toml` and its one line of loading; the error's `key`, `writers`, `check_tables`, `schema.walk`'s `found`, `did_you_mean`'s `Near`; `overlay.read_text`; `positions.py`, `places.py`; `heimdall check --json`, and `path:line:col` in its text | the probe: no crash, 90 % on the key itself; I-191 closed; the fast suite as before | 0 | L |
| B · the service | `core/editor/`: the loop, readings, findings, help in an errand | [01](01_Service.md) § Tests, but cards and lists | A | L |
| C · cards | the catalogue, card findings, hover, Pythia's keys in `to`; both TextMate grammars; `editor/build.py`: the packer (a `.vsix` is a zip) and `--install` | no warning on a fixture card; each ED-08 form scoped as listed | B; round 70 reviewed; Pythia's `xmldoc/` on this PC | M |
| D · VS Code | the client, sidebar, hand-off, status | [02](02_VSCode.md) § Checked by. ⏸ **You use it on your own errands** | B | M |
| E · the look | icons, step 1 then step 2; `build.py`'s generators equal to today's output, then the palette; `SOURCES.toml` | contrast and coverage tests. ⏸ **Before and after shown to you before they replace today's** | the packer | M |
| F · Zed | the theme, the icons, the tasks | [03](03_Zed.md) § Checked by | E | S |

Rough work and downloads go in `~/Scratch/editor/`. After D and E, `docs/live/editor.md` states what holds; the guide's page waits for a crystallise.

## The audit, each item homed

| Item | Home |
|---|---|
| ED-01 the stale `.vsix` | E: built, never committed; a test compares the archive with its sources |
| ED-02 three broken links · ED-03, IN-01 coverage | E |
| ED-04 the icon build's hidden input | E: our own drawings; what is copied is pinned |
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
| DG-05 chain and options | A, B: loading and `check_tables`. **Postponed:** what only planning finds; looked at again after B |
| DG-06 cards | C, for Pythia. **Postponed:** the other generators |
| DG-07 plots and reports | B: loading, `validate`, `check_figures`. **Postponed:** the two plot checks that need a plan |
| DG-08 the machine | D: which `heimdall`, which Pythia. **Postponed:** missing packages |
| DG-09 C++ and Python includes | **Postponed:** a `compile_commands.json` from `heimdall build` is the likely way, and helps every editor |
| DG-10 data files | C: YODA's grammar and outline. **Postponed:** findings in data |
| VC-01 colour · VC-02 icons | E |
| VC-03 languages · VC-04 intelligence | B, C. **Postponed:** rename, references, semantic tokens |
| VC-05 tasks, debugging, environment | A: the binding. D: the hand-off. F: two tasks, for both editors. **Dropped:** a debugger, changes to the terminal's environment |
| VC-06 sidebar and status | D |
| VC-07 previews, notebooks, timeline | D: a Run's log as text. Other formats have viewers, the developer's own. **Postponed:** the rest |
| VC-08, ZD-08 AI | A: `heimdall check --json`. **Postponed:** the rest |
| VC-09 placement and trust · VC-10 packaging | D |
| ZD-01, ZD-02 theme, icons | F, from E's sources |
| ZD-03 to ZD-06 languages, service, tasks, environment | F: tasks. **Postponed:** languages and the service, until Zed is in use. **Dropped:** a debug locator |
| ZD-07 no sidebar | F: the console |
| ZD-09 packaging · ZD-10 remote | F. **Postponed:** the registry |

At the close, what is postponed becomes one issue, I-81 rewritten, and the audit folder is deleted.
