# Round 71 · The editor: the ground, the service, cards, VS Code

Stage 3 of [work](../../../docs/rules/work.md). Source: [design 35](../../design_plans/35_editor/00_Plan.md), approved by the developer on 2026-12-25, its phases 0 to D. E (the look) and F (Zed) are a second round. **Written 2026-12-25 at `9b8b38e7`. Not ordered: building waits for the developer's word, and for [round 70](../70_cards/00_Plan.md)'s review.**

The design says what each part does and why. A step here says what to build, where, and how it is checked; where it names a section, that section is part of the step.

## The gate (all answered in design 35)

| | Decided |
|---|---|
| E1 | one service in Python, Heimdall's own code; VS Code first |
| E2, E6 | Runs are shown. What only reads runs at once, Plan and the console with it; what acts is typed in a terminal and waits for Enter |
| E3 | the developer installs it; nothing is published |
| E5 | `vscode-languageclient` 12.0.0 and nine packages from `registry.npmjs.org`, pinned by version and hash, no bundler: approved |
| | the binding is a table a machine in the work dir's `heimdall.toml`; the service comes before the look |

**Assumptions that stand unless corrected:**
- Nothing is pushed, rebuilt or published, and no identity or seed moves. No real work dir is written: the binding is tried on scratch copies.
- `editor/build.py --install` is never run on the developer's own editor. Tests install into a scratch `--extensions-dir`.
- P4's test opens a VS Code window on this PC's own screen (`DISPLAY=:0`) for about a minute.

## Found while planning (at `9b8b38e7`)

Tried on 2026-12-25, in `~/Scratch/editor/`:

- **`positions.py` works as designed.** A trial of 60 lines on `tomllib._parser` placed every key and value of the 178 tracked TOML files, each value read again from its own range. In 2,200 fixture errands cut off anywhere, no whole line above the cut lost its place. The largest errand schema (114 kB) took 5 ms. (`positions/pos.py`)
- **I-338 is eight places,** 456 crashes in 10,486 loads: `config.py:202`, `:221` (`_retired`), `:419`, `:423` (`_tools`), `config_imports.py:382` (`_imports`), `:394` (`_run_entries`), `:407` (`_with_imports`), `:533` (`_own_of`). (`crash.py`, 38 s)
- **I-191:** of 13 wrong references put in an import, 11 are blamed on the importing file and one, an unknown `uses`, on no file. A wrong type is already blamed rightly. All twelve name a key path that `writers` knows, so one function can put them right. (`i191.py`)
- **The ten packages load with no bundler.** Their hashes match the registry's; required as an extension would, with stand-ins for the `vscode` module, the client's 124 files load. 652 kB to fetch, 2.5 MB without `.d.ts`. Three licences: MIT, ISC, BlueOak-1.0.0. (`npm/`)
- **No node is needed.** The installed VS Code (1.151.1) runs a script as Node 24 with `ELECTRON_RUN_AS_NODE=1`, and holds `vscode-textmate` and `vscode-oniguruma` in `resources/app/node_modules.asar`. Today's grammar was scoped so: ` ! x` after a value comes out as part of the string (ED-08).
- **The Pythia catalogue is here:** `stack/pythia8/share/Pythia8/xmldoc/`, version 8.319, in `Version.xml`.
- **`App_Pythia` is not built on this PC** (`Himinbjorg/apps/` does not exist), so planning a Pythia errand is refused here. Round 70 met it with placeholder executables (its N1).
- **No module of `framework/core/` may name a tool** (`tests/test_imports.py`, V60), so the design's `core/editor/pythia_settings.py` cannot be: the catalogue's reader goes in Pythia's folder (P3.2). The design says so now.
- **`test_identity_golden` plans every fixture errand,** so none can be added for I-191 (P1.4).
- **`heimdall log`'s words are in `core.cli`** (`log.account`), as `[heimdall]`'s flags are. The service is below `core.cli`, so both are handed to it.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P0](P0_defects.md) | I-351, I-338, I-353, I-357 | each issue's own test | round 70 reviewed | S |
| [P1](P1_ground.md) | the binding; errors that know their place; `positions`, `places`; `check --json` | the probe: no crash, 90 % on the key itself; I-191; the fast suite | P0 | L |
| [P2](P2_service.md) | `core/editor/`: the loop, readings, findings, help in an errand | [01](../../design_plans/35_editor/01_Service.md) § Tests, but cards and lists | P1 | L |
| [P3](P3_cards.md) | the catalogue, a card's findings and help; both grammars; the packer | no warning on a fixture card; ED-08's forms scoped; an archive holds what its sources do | P2 | M |
| [P4](P4_vscode.md) | the sidebar's requests; the extension | 01 § Tests, its lists; [02](../../design_plans/35_editor/02_VSCode.md) § Checked by | P3 | L |
| [P5](P5_close.md) | live doc, generated pages, the suites, hand-over | both suites; ⏸ the developer uses it | P0–P4 | S |

## How a step is done

1. A test that fails on the old code, then the code, then the step's named check, then the commit, with its part of `docs/live/editor.md` in it (P1.1 makes that page).
2. **Every check runs** from the repo's root with the stack loaded (`source gjallarhorn.sh`), under `taskset -c 0-5 nice -n 10`, once `pgrep -af pytest` shows no other session's. A step runs its named check, never a whole suite.
3. Commits stage named paths. Other sessions' changes may be in the tree: leave them.
4. A setting read from outside is a key with a default in `framework/schemas/editor.toml`, never a constant.
5. New files stay under 800 lines, each with the one job the design's table gives it.

**Stop rule.** A check that fails outside the step's scope gets an entry in `Implementation_Issues.md`, with its output; the step is `blocked` and the next that does not need it goes on. **One failure stops the round:** a golden identity or a fixture's baseline that moves. It is never regenerated: report it and wait.

## Decision log

- **`where` is split in one place,** `core/primitives/where.py`, below the loader, since the loader needs it for I-191 and `core/editor/places.py` for ranges.
- **One mistake a key.** With `found`, a key's first refusal is kept and the next key goes on: a `try` around each key, not fourteen raises rewritten.
- **`heimdall check` still stops at an errand's first mistake,** in text and in `--json`. The editor shows more at once, and its first is `check`'s.
- **`tools.check_tables` covers the tools some configuration runs,** since `check` plans those alone. An unused table keeps its warning. So the editor and `check` agree.
- **The client reads `[machines.<host>]` with a small reader of its own,** `binding.js`, a file the design's table does not have: it must know what to start before anything of Heimdall's runs. It takes plain `key = "text"` lines; anything else it does not read, and says so. One corpus holds it equal to Python's.
- **`Choose`** (no table for this machine) asks for a checkout folder, `heimdall.heimdall` first, and types `… recognise --bind` in a terminal, waiting for Enter. The plugin itself writes no file.
- **A Run's log opens as a read-only text,** `heimdall-log:<id>`, filled by `heimdall/run {id, log: true}`. The requests stay six.
- **The packages are named in `editor/packages.toml`** (name, version, address, sha512) and fetched to Himinbjorg's `forge/downloads/npm/`, each named with its size first.
- **All three `.vsix` leave git at P3.6,** the theme's and the icons' too: the packer makes them from their sources as they are. Their repair is the next round's.
- **A tool's catalogue is its folder's,** `[editor] catalogue` and `catalogue.py`. Only Heimdall's own is run, never a work dir's.
- **Folders:** `editor/heimdall/`, `editor/languages/` (once `cmnd-syntax/`). `theme/` and `icons/` take their names in phase E.

## Always / Never

- **Always:** a rule lives where `heimdall check` reads it; the plugin draws what the service answers; an answer for an old version of a file is dropped.
- **Never:** a program, a write or a plan from opening, typing, hovering or refreshing. A fork of the service is no program: it executes nothing.
- **Never** the word "valid": say what was checked.
- **Never** an edit of `tests/golden/identity_parts.json` or `tests/reference/`; a fixture changed only with the test that needs it, and noted.
- **Never** a real study's name, or this PC's paths, in a test, a fixture, a picture or the docs.

## The ledger

**Design 35, file by file**

| Item | Where |
|---|---|
| 01 § Which Heimdall answers | P1.1, P1.2; the client's half P4.3 |
| 01 § Protocol | P2.1, P2.2 |
| 01 § A reading; the overlay; which reading a file gets | P1.7; P2.2–P2.4 |
| 01 § Diagnostics; placing; the quick fix | P1.3–P1.9; P2.3–P2.5 |
| 01 § Help in an errand | P2.6, P2.7 |
| 01 § Cards | P3.1–P3.4 |
| 01 § The sidebar's requests | P4.1, P4.2 |
| 01 § Tests | in each step; no effect and time P2.8, P4.8 |
| 02 § Starting; every state of the view | P4.3, P4.4 |
| 02 § The sidebar; accessibility | P4.4 |
| 02 § Handing off | P4.5 |
| 02 § Status; settings; YODA's outline | P4.6 |
| 02 § Checked by | P4.7; by hand: P5.3 |
| 03 Zed | the next round |
| 04 § Card grammar; YODA grammar; snippets; the corpus | P3.5 |
| 04 § Theme; icons; licences | the next round; the packages' notices P3.6 |
| 05 phases 0, A, B, C, D | P0, P1, P2, P3, P4 |
| 05 phases E, F | the next round |
| 06 viability | read: its answers are in 01 to 05 |
| 00 § Not yet specified: Zed's tasks | the next round |
| 00 § Not yet specified: live numbers over Remote-SSH | measured here in P4.8, over ssh by the developer (P5.3) |

**The editor audit** (as [05](../../design_plans/35_editor/05_Phases.md) homes it)

| Item | Where |
|---|---|
| ED-01 | P3.6 |
| ED-08 | P3.5 |
| ED-09 | P2.4 |
| ED-10 | P1.10 (the words), P2.8 |
| ED-11 | P1.8, P1.9 |
| ED-12 | P4.1 |
| DG-01 to DG-04, DG-07 | P2.3–P2.5 |
| DG-05 | P1.6 |
| DG-06 | P3.3 |
| DG-08 | P1.1, P4.3 |
| DG-10 | P3.5, P4.6 |
| VC-03, VC-04 | P2.6, P2.7, P3 |
| VC-05 | P1.1, P4.5 |
| VC-06, VC-07, VC-09, VC-10 | P4; P3.6 |
| VC-08, ZD-08 | P1.10 |
| ED-02 to ED-07, IN-01, VC-01, VC-02, ZD-01 to ZD-07, ZD-09, ZD-10 | the next round |
| what 05 postpones or drops | [Postponed](Postponed.md) |

**The design audit (35.1)**

| Item | Where |
|---|---|
| C1, C2 | P4.5; `files` P2.3 |
| C3 | P2.5 |
| C4 | P4.4 |
| R1, R2, R3 | P4.1, P4.4, P4.6 |
| L1, L2, L3 | P3.3, P3.5; P3.6; P4.6 |
| L4's order | this plan; its tasks file: the next round |
| T1 to T3 | the next round |

**Issues**

| Item | Where |
|---|---|
| I-351 · I-338 · I-353 · I-357 | P0.2 · P0.3 · P0.4 · P0.5 |
| I-191 | P1.4 |
| I-81 | stays, rewritten at the close: what is postponed |

## Progress

- 2026-12-25: written. Waits for round 70's review and the developer's order.
