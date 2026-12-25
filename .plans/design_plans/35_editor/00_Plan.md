# Design 35: the editor plugins

Stage 2 of [work](../../../docs/rules/work.md). Source: the [editor audit](../../audits/editor/00_Index.md) (I-81). **Status: written 2026-12-23; its first gate, E1–E4, answered the same day; its second, E5–E6, and the approval are open. Nothing is built.** Checked again 2026-12-25: [06 Viability](06_Viability.md) says what of these files no longer stands, and its gate takes the place of the second.

## Intent

Someone writing a study finds a wrong key, a missing card or an unknown Pythia setting while typing it, not at `heimdall check` or in a failed Run. The same window shows what each configuration will run and how its Runs are doing. The first user is the developer, in VS Code; others, and Zed, follow without a redesign.

- **Goals:** errors on the right line as you type; completion and hover from Heimdall's own schema and the installed Pythia; a sidebar of errands and Runs; readable cards and YODA files; a repaired theme and icon set.
- **Non-goals:** a second console; editing an errand through a form; previews of ROOT or YODA plots; AI tools; a new debugger; public release now.
- **It fails, even if it works, when:** an editor says something `heimdall check` does not, a keystroke runs a program or writes a file, or a click starts physics.

## The first gate (answered 2026-12-23)

| | Asked | Answer |
|---|---|---|
| E1 | the shape | one service in Python, Heimdall's own code; VS Code first, then Zed through a thin plugin |
| E2 | Runs in the editor | show them, and hand every act to a terminal as a `heimdall` command |
| E3 | who installs it | the developer now, perhaps others and the public later; Heimdall's licence, for its own artwork too; outside artwork is mostly open or free |
| E4 | the look | kept, and repaired |

**Approaches weighed for E1.** The service costs a protocol and a process, and keeps one owner for every rule. TypeScript in VS Code alone would be quicker to a first version, and write the rules a second time. Looks and languages alone would be small, and could not see an import, a quantity or a card.

## Found while planning (2026-12-23, at `516cdb60`)

Measured on a scratch copy of the fixture work dir, with the base's Python 3.12.15.

- **The audit holds** on `check` and planning (ED-10), on errors (ED-11) and on `runs --json` (ED-12); each was read again.
- **The audit missed that both editors are here:** VS Code 1.141.0, used daily, and Zed 1.31.0, whose logs stop on 2026-12-10. The installed `cmnd-syntax` is ED-01's stale one. The colour theme chosen in VS Code is `HEP Contrast Light`, from before the rename.
- **Loading is safe to run while typing.** `config.load` on the eleven fixture errands took 5–25 ms (56 ms for the first), wrote nothing and started no process (`strace`). Loading can still execute a work dir tool's `provider.py` ([quantities.py:345](../../../framework/core/errand/quantities.py#L345)); planning is what runs the card checker.
- **Errors can be placed as they are.** Some 60 keys of each of the eleven errands were misspelt, then given a wrong type: 1,342 loads in 7 s. Of 941 refusals, 846 (90 %) named the file and the key itself, 33 its table, 55 the place the mistake breaks, 4 the file alone and 3 no file. So the 566 `raise HeimdallError` of `core/errand`, `core/tools`, `core/primitives` and `plots` stay as they are.
- **A defect: a wrong type can crash the loader.** 102 of those loads ended in a `TypeError` or `AttributeError`; `[errand] configuration = ["a"]` is one ([config_imports.py:523](../../../framework/core/errand/config_imports.py#L523)). It is I-338, and phase A's first step.
- **The console has the facts an editor needs:** [errand_facts.py](../../../framework/core/ui/errand_facts.py) reads an errand without planning, and `runs_facts.acts_of` says what may be done with a Run by its state. The audit does not mention them.
- **One process can serve several work dirs.** A parent that holds only the imports (184 ms, Textual not among them) forked a child a reading, and each child set its own `HEIMDALL_WORK`: two copies of one errand with different `events` were each read rightly, in 27 ms at the median and 35 ms at most.
- **`heimdall` needs no loaded environment** ([bin/heimdall](../../../framework/bin/heimdall)), so an editor need not source `gjallarhorn.sh`.
- **Pythia's settings are on disk:** 1,835 in the installed `xmldoc/`, with type, default, range and text, read in 10 ms. All 89 settings of the five fixture cards are among them.
- **Nothing needed is missing from the base but client code:** it has no `pygls`, `tomlkit` or `tree-sitter`; the service is small enough for the standard library.

## The parts

```
 VS Code                              Zed
 heimdall (extension.js)              heimdall (Rust, thin)
 heimdall-theme · heimdall-icons      heimdall-theme · heimdall-icons
        │  LSP + 6 requests                  │  LSP
        └───────────────┬────────────────────┘
                heimdall __lsp            one process a window
                core/editor/              a new layer: core.cli > core.editor > core.ui
                        │ a fork a reading
        config.load · schema · explain · cards · errand_facts · watcher
```

| File | What it specifies |
|---|---|
| [01 The service](01_Service.md) | the process, readings, diagnostics and where they land, completion, hover, cards, Runs |
| [02 VS Code](02_VSCode.md) | the extension: sidebar, acts, status, settings, trust, every state |
| [03 Zed](03_Zed.md) | what Zed gets, its packages, what it cannot do |
| [04 Languages and look](04_Look.md) | grammars, theme, icons, licences |
| [05 Phases and ledger](05_Phases.md) | the build order, each phase's check, every audit item homed |

## The second gate (open)

- **E5 · Downloads.** Invariants ask for each by name.
  - (a) **Recommended.** Both sets. For VS Code: `vscode-languageclient` 12.0.0 with its dependencies, and `@esbuild/linux-x64` 0.28.2, from `registry.npmjs.org`: about 14 MB unpacked, 11.4 of them esbuild, pinned by hash, kept in `forge/downloads/`. For Zed, at phase F: Rust's `wasm32-wasip2` target through `rustup`, and the `wasi-sdk` archive Zed fetches from GitHub to compile a grammar. Their sizes are not looked up; I would name them before phase F.
  - (b) VS Code's alone; Zed keeps the theme and icons, which need no download.
  - (c) None: the VS Code client is written by hand, some 400 lines to keep in step with the protocol.
- **E6 · What a click does in the terminal.**
  - (a) **Recommended.** A command that only reads (`check`, `show`, `log`, `watch`) and `run --plan` run at once. One that acts (`run`, `stop`, `pause`, `draw`, `report`) is typed and waits for your Enter, so the exact line is seen before anything starts.
  - (b) Every command runs at once.
  - (c) Every command waits for Enter.

## Assumptions (correct any)

- Linux, and Linux over VS Code's Remote-SSH. A Mac is untried; Windows is not aimed at.
- The sidebar lists the open work dir's Runs, not those of other registered work dirs.
- The generators become Python (`editor/build.py`), so nothing needs `node`; the palette becomes the `palette.toml` its manifest already claims. Their output is held equal to today's before any colour changes.
- The `.vsix` files leave git: they are built into `forge/editor/`, and `editor/build.py --install` installs them.
- Your VS Code settings are yours: you choose `Heimdall Contrast Light` in place of the old theme, and remove `local.hep-contrast`.

## Decision log

E1–E4 are above. Mine, while writing, each yours to overturn:

- **A fork a reading.** The parent keeps the imports warm and never loads a work dir. A child sets the roots of its document's work dir, reads, answers and ends: no stale cache, two work dirs never mix, a crash loses one answer, a slow reading is killed.
- **The editor never says "valid".** It says what was checked. The native card check stays in `heimdall check`.
- **An unknown card setting is a warning.** Pythia's own reader has the last word.
- **`run.schema.json` is not given to a TOML plugin.** It refuses a partial import file and does not know a work dir's own tools (ED-09), and would say each mistake twice.

## Always / Never

- **Always:** a rule lives where `heimdall check` reads it; the root and the command are visible at every act; an answer for an old version of a file is dropped.
- **Never:** a program, a write or a plan from opening, typing, hovering or refreshing; a change to an identity or seed; a rebuild; a work dir's code run in an untrusted window; a real study's name in a fixture, a screenshot or an example.

## Not yet specified

- **Zed's handling of code lenses, inlay hints and a second server on TOML** (fog; phase F's first step tries each on 1.31).
- **Whether the staff's live numbers reach the sidebar fast enough** from `watcher.find.Reader` over Remote-SSH (phase D measures it).

## Progress

Written 2026-12-23. Viability checked 2026-12-25. Next: the gate of [06](06_Viability.md), then 01 to 05 rewritten to it and the developer's approval; then an implementation round, on the developer's order.
