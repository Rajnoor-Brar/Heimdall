# 05 · Phases and ledger

Built in this order, each verified before the next. Two implementation rounds: 0 to D, then E and F. The service comes before the look (the developer, 2026-12-25): E needs C's packer, and F's tasks need A.

| Phase | Builds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 · defects | I-351 `check` runs the plot checks; I-338, a wrong type; I-353, a log's path; I-357, a silent overseer beside a second Run. Cards (I-352, I-354) were round 70's: [cards](../../../docs/live/cards.md) | each issue's own test | – | S |
| A · the ground | the binding in `heimdall.toml` and its one line of loading; the error's `key`, `writers`, `check_tables`, `schema.walk`'s `found`, `did_you_mean`'s `Near`; `overlay.read_text`; `positions.py`, `places.py`; `heimdall check --json`, and `path:line:col` in its text | the probe: no crash, 90 % on the key itself; I-191 closed; a card's refusal on its line; the fast suite as before | 0 | L |
| B · the service | `core/editor/`: the loop, readings, findings, help in an errand | [01](01_Service.md) § Tests, but cards and lists | A | L |
| C · cards | the catalogue, card findings, hover, Pythia's keys in `to`; both TextMate grammars, with YODA's folds; `editor/build.py`: the packer (a `.vsix` is a zip) and `--install` | no warning on a fixture card; each ED-08 form scoped as listed; an archive holds what its sources do | B; round 70 reviewed; Pythia's `xmldoc/` on this PC | M |
| D · VS Code | the sidebar's requests (`errands.py`, `run_list.py`); the client, sidebar, hand-off, status, YODA's outline | [01](01_Service.md) § Tests, its lists; [02](02_VSCode.md) § Checked by. ⏸ **You use it on your own errands** | C | L |
| E · the look | icons, step 1 then step 2; `build.py`'s generators equal to today's output, then the palette; `SOURCES.toml` | contrast and coverage tests. ⏸ **Before and after shown to you before they replace today's** | C, for its packer | M |
| F · Zed | the theme, the icons, the tasks | [03](03_Zed.md) § Checked by | E; A, for the tasks | S |

Rough work and downloads go in `~/Scratch/editor/`. After D and E, `docs/live/editor.md` states what holds; the guide's page waits for a crystallise.

## The audit, each item homed

| Item | Home |
|---|---|
| ED-01 the stale `.vsix` | C, with the packer: built, never committed; a test compares the archive with its sources |
| ED-02 three broken links · ED-03, IN-01 coverage | E |
| ED-04 the icon build's hidden input | E: our own drawings; what is copied is pinned |
| ED-05 rights | E: `SOURCES.toml`; the icon bank before anything is public |
| ED-06 the theme's metadata | E: `palette.toml`; the unreferenced `heimdall-contrast.json` removed |
| ED-07 contrast | E |
| ED-08 the card grammar | C |
| ED-09 the schema's reach | B: not associated; the service reads each kind of file by its own reader |
| ED-10 checking has effects | B: loading only, `strace`d. The docstrings of `check` and `run --plan` that say nothing is written, and `heimdall plan`'s help, which says nothing runs, are corrected in A |
| ED-11 ranges | A, B |
| ED-12 a Run's identity | D: the record's path |
| DG-01, DG-02, DG-03 parse, imports, paths | B |
| DG-04 configurations and quantities | B: what loading checks, and point counts |
| DG-05 chain and options | A, B: loading and `check_tables`. **Postponed:** what only planning finds; looked at again after B |
| DG-06 cards | C, for Pythia. **Postponed:** the other generators |
| DG-07 plots and reports | B: loading, `validate`, `check_figures`. **Postponed:** the two plot checks that need a plan |
| DG-08 the machine | D: which `heimdall`, which Pythia. **Postponed:** missing packages |
| DG-09 C++ and Python includes | **Postponed:** a `compile_commands.json` from `heimdall build` is the likely way, and helps every editor |
| DG-10 data files | C: YODA's grammar. D: its outline. **Postponed:** findings in data |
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

## The design audit (35.1), each finding homed

[Its fourteen findings](../../audits/35_1_editor_design/00_Index.md) were each checked against the code on 2026-12-25, by a reader told to refute them.

| Item | Home |
|---|---|
| C1 Plan starts a checker | [02](02_VSCode.md) § Handing off: said, and still one click (the developer). It starts no Run and by default leaves nothing |
| C2 unsaved imports and cards | 02 § Handing off; `files` in [01](01_Service.md) |
| C3 what "checked" means | 01 § Diagnostics: no quick fix from an old reading. The rest was there |
| C4 one errand name in two work dirs | 02 § Accessibility: ids by path |
| R1 queued is not submitted | 02, the Run row: the console's words |
| R2 a hidden sidebar | 01 § The sidebar's requests; 02 § Status |
| R3 several launches | 01: `attempt` in the answer. **Dropped:** a notice that opens one launch's section; the log shows them all |
| T1 dark punctuation | [04](04_Look.md) § Theme |
| T2 other backgrounds | **Dropped:** the rule covers the sidebar and the faint roles. A selection too heavy is looked at when E is shown |
| T3 icons that lead nowhere | E, as ED-02 and ED-03 |
| L1 overlapping card rules | 01's severity; 04's order of rows |
| L2 the packaged grammar | C, as ED-01 |
| L3 YODA's outline | 02 § Starting; D |
| L4 the tasks file, the phase order | [03](03_Zed.md); the table above |
| the visual comparison | the two pauses, D and E: there is nothing to compare before |

**Found by that check, not in the audit:** Plan and the console shared a terminal, whose keys act (02 § Handing off); a killed overseer's Run stayed live (01, `unheard`; I-357, in the console too); a tracked tasks file held one machine's paths (03); a Run started with the sidebar shut was never followed, and the scan read every work dir (01); a card's `F:N` had no rule for its place (01 § Diagnostics); the light theme's fourth bracket (04).

At the close, what is postponed becomes one issue, I-81 rewritten, and both audit folders are deleted.
