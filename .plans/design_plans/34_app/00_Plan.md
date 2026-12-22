# Design 34: the app, from the prototype

Stage 2 of [work](../../../docs/rules/work.md). Source: the developer's words of 2026-12-22 ("the prototype had much more app like ui", "`heimdall` wasn't meant to be just a fancy run list", "Plan it next", then: analyse the prototype thoroughly, adjust its layout and organisation where today's features or Heimdall's design ask for it, polish it where it is too rough). It replaces [design 31's 06](../31_overhaul/06_UI.md) for the app; 06 still owns the watcher. **Status: approved 2026-12-22; U1–U6 answered, all (a). Building: [round 68](../../implementation/68_app/00_Plan.md).** Built after round 67, before [design 33](../33_registry/00_Plan.md).

| File | Holds |
|---|---|
| this file | what went wrong, what was found, the frame, the gate, the phases |
| [01_Pages.md](01_Pages.md) | each page: its layout, what it reads, what each control does |
| [02_Ledger.md](02_Ledger.md) | every part of the prototype: kept, changed or dropped, and why |

## What went wrong, so that it does not again

Design 31 said "built from the prototype" and specified only Watch. Round 63's P9b and P9c named the prototype's files to carry (`chrome.py`, `aer_view.py`, `selector_menu.py`, `run_view.py`, `command_view.py`); the implementer left the frame, the picker, the menus and the forms out, and logged the steps done. The frame alone was noted (V679). The review filed nothing, since the page tests compare the app with pictures of itself. Hence here: a ledger with a line for each part, pictures shown to the developer, and two stops where the developer uses the app.

## Context

Read from `main` at `875e1574`; the prototype (`~/Sandbox`, `241499c`) read whole, drawn in 18 states and driven. Its sizes and times are from this PC.

**The prototype, what is strong:** one frame round every page; the errand tree; cards with coloured states; a form for each command that shows the line it will run; the Run tree that fills a command's Run; both themes.

**Where it is rough:**
- An address typed on Run is ignored while an errand is chosen: `Demo/jets scale` typed, the line still names the first errand (`build_run_command` reads the errand first).
- At 80×24, a terminal's usual size, the errand list is one row high and the flag chips are cut off.
- The rail holds 38 commands in 44 rows. At 150×46 it shows 26 of them, at 80×24 ten rows; two names are cut (`reprodu…`, `reinsta…`).
- A command's output is under its form, so on a tall window most of it is below the edge. Its short mode puts it beside the form, which is better.
- Density: `balanced` closes every job card while `micro` and `compact`, the smaller ones, open them; an app started at `full` shows them closed.
- Density and mode take a two-row panel on every page, for settings changed rarely.
- Stop and Delete act at one press.

**What its data assumes and Heimdall 3 does not have:** job numbers `[1]` and queue slots; `Dispatch`, `Prioritise`, `--queue`, `--on SITE` (design 33 builds them); `--logs` and `--journal` (now `--keep`); `parallelism`; deleting or forgetting a Run (no command does); ten flags on five commands (`plot --objects`, `unify --via`, `stats --detach`, `u-env stack --quick` among them).

**What Heimdall 3 has and it does not show:** foremen, workers and their tools; Slurm jobs pending with their reason; run-level stages (`pre` to `plot`); points waiting; each number's method; a task's logs; attempts; marks.

**What today's code already gives:**
- The parser knows every command, flag, choice and help line: 42 commands, four arguments without help. `completion.KINDS` says what each argument is (a Run, an errand, a file…). So forms and pickers are generated, and cannot fall behind the CLI.
- `configs.ls_rows` lists errands, configurations and descriptions, and says which file does not load. A real study's 34 take 2.0 s, so they load beside the screen, not before it.
- `watcher.runs.scan` finds Runs in every registered work dir; `attempts.jsonl` holds how each ran and ended; `watcher.view` holds a live one.
- Commands that delete or change much already say what they would do first (`--plan`, or no `--yes`).

**What is wrong in today's app, beyond what is missing:** Run looks in `errands/`, not `configs/`, so it offers nothing (I-318). Tables take the terminal's colours, not the theme's. `s` and `k` stop and kill at one key. A Run of another registered work dir is listed, but a command on it would run in this one. `[ui] refresh`, in 06, is read by nothing.

**Cost of the prototype's Watch cards** (widgets a tool row), a refresh: 24 points 68 ms, 96 points 225 ms, 256 points 632 ms; opening 256 takes 6.2 s. Fine on a PC, too slow for a Slurm Run opened whole.

## The frame

```
HEIMDALL                                         work dir  study ▾   3 live
                                                 2 assignments · 6 errands
▌run             ┌ page ────────────────────────────────────────────────┐
 runs      3     │                                                      │
 watch     ●     │                                                      │
                 │                                                      │
 results         │                                                      │
 records         │                                                      │
 library         │                                                      │
 sites           │                                                      │
 work dir        │                                                      │
 machine         └──────────────────────────────────────────────────────┘
 ↵ choose  p plan  r run  / find   │   ? keys  ^p any command  t theme  q quit
```

- **The rail** follows the work: run an errand, see the Runs, watch one, use its results, look into its records; then what they stand on. `runs` shows how many are live, `watch` a dot when its Run is.
- **Every command stays reachable.** The six lower entries hold the rest of the CLI, each command a chip at the page's top, one form for all. `ctrl+p` finds any command by a part of its name or help.
- **One selected Run** is carried between pages: chosen on Runs, it is what Watch, Results and Records open on.
- **The key bar** names the keys of the page in front, and each is clickable. Letters act only when no text field has the focus. `?` lists them all.
- **Sizes:** 80×24 must be fully usable. Under 110 columns a page's two halves become one, its second reached by a chip or `enter`. The large banner shows from 40 rows up.
- **Room to breathe:** every panel has a blank row above and below its content and three columns at each side; a blank row parts one group from the next, a line parts one Run or point from the next, and what belongs together shares the margin column (21 wide, right-aligned, a thin rule), as in the prototype. One panel does one thing; two side by side only where one fills the other (Run, the command pages). Under 30 rows the blank rows inside a header go first.
- **Colour** comes only from the two themes, tables included, and every state is a word as well as a colour.

## How a command runs from the app

- **As a child process,** `heimdall … --plain`, the line shown before and after, its output streamed, its exit and time at the end. A failure's hint stays on screen.
- **In the right work dir:** a command on a Run runs in that Run's work dir, whichever is in front.
- **Two steps for what deletes or changes:** `clean`, `prune`, `adopt`, `archive`, `reinstate` and `build` run first as `--plan` (or without `--yes`), and a `Do it` button then appears under what they said.
- **Step aside for what talks:** `site` with a command to run there, `stack build`, `image build`, `bifrost`, and any command that asks a question the form cannot answer, run in the plain terminal while the app waits (`App.suspend`), then it returns.
- **A launch is detached,** then opens on Watch. When a Run with other points exists, the refusal is shown with two buttons, `Overwrite` and `New serial`, which are its two flags.
- **Asks to a live Run:** Stop asks "stop it? enter / esc" in the key bar; Kill is offered only on a Run already asked to stop.
- **Changing work dir** restarts the app in the other one (`exec`), so nothing read from the first is kept. The shell's own work dir does not change.

## The gate

- **U1 · The rail.**
  - (a) **Recommended.** By what you work on, nine entries as above; the other commands are chips on their page, and `ctrl+p` goes to any. All nine show at 80×24.
  - (b) The prototype's: every command its own entry, scrolling.
- **U2 · What `heimdall` opens on.**
  - (a) **Recommended.** Runs when one is live, otherwise Run. A key, `[ui] open`, fixes it.
  - (b) Always Run, as the prototype. (c) Always Runs, as design 31.
- **U3 · Density.**
  - (a) **Recommended.** Three (`compact`, `normal`, `full`) on `+` and `-`, each showing more than the last, no panel; the layout follows the window by itself.
  - (b) The prototype's five, with tall, short and auto, in their panel.
- **U4 · Errand choices.**
  - (a) **Recommended.** A card beside the tree holds the errand's configurations and options, always open; under 110 columns `enter` opens it over the tree.
  - (b) The prototype's floating menus from `cfg` and `Opts` buttons.
- **U5 · Where your preferences are kept.**
  - (a) **Recommended.** `[ui]` (`open`, `theme`, `density`, `refresh`) in `machine.toml`, its defaults in `schemas/defaults/ui.toml`; the app writes nothing, so `t`, `+` and `-` last for the session.
  - (b) The app also remembers the last theme and density, in a file of its own in Himinbjorg.
- **U6 · Deleting a Run.**
  - (a) **Recommended.** Not in the app: no command deletes a Run. Records offers `clean`, and `archive` for an assignment.
  - (b) Design a `u-rec delete` first, as its own work, then a button for it.

## Phases

| Phase | Builds | Verified when | Size |
|---|---|---|---|
| U-A | the frame: header, rail, key bar, sizes, themes in tables, `[ui]`, work dir switch; the picture tool | every page's frame at 80×24, 110×30, 150×46 and 190×50, both themes | M |
| U-B | Run: tree, errand card, options, the line, Plan, Run | an errand of the fixture work is planned and launched from the page, by keys alone and by mouse alone | M |
| ⏸ U1 | **you use the frame and Run** in your own work dir, the prototype beside it | your word | |
| U-C | Runs: current, past, a Run opening in place, its actions | each action's line is the CLI's; a Run in another work dir is acted on there | M |
| U-D | Watch: header, stages, and its three views: foreman cards, points, log | 256 workers opened refresh within 100 ms; the four recorded cases drawn | M |
| U-E | the six command pages, generated forms, pickers, output, `ctrl+p` | every command of the parser is on one page or in the list of those left out | L |
| ⏸ U2 | **you use all of it** on a live Run | your word, and every ledger line answered | |

- **Each phase's check includes the ledger:** its lines marked `built` with the picture or test that shows it. A part not built is brought back as a question, never noted as a decision.
- **The review** gets the ledger and the prototype, and compares them itself.
- **Tests:** a snapshot a page at 80×24 and 150×46; what a control does is tested by driving it and reading the line it runs, not by a picture. The rail's test fails when a new command has no page.

## Assumptions (correct any)

- Round 68 is this one; design 33 follows as round 69 and adds its queue to Runs and `--on SITE` to Run. Until then neither shows a control for them.
- The two themes, the banner's letters and the card style are kept as drawn in the prototype.
- No new package: Textual 8.2.8 has all that is used. No download.
- `heimdall runs -w`, `--plain` and every command keep working without the app.
- The prototype stays in `~/Sandbox`, untouched.

## Not yet specified

- How long a scan of the registered work dirs takes on a cluster's file system (0.25 s for a copy of one here). Measured in U-C; it runs beside the screen either way.
- Whether a report or a page of plots can be opened from Results on a machine reached by ssh. U-E prints the path, and opens it only where there is a display.

## Always / Never

- **Always:** the line shown is the line run; every control has a key; a number is the staff's, with its method; what a page cannot read, it says.
- **Never:** arithmetic on a `.state` number in the app; a staff socket opened; a write into a work dir but through a command or an ask; a build, a download or a delete at one press; an identity or seed changed; a real study named in a test or picture kept in git.

## Decision log

- 2026-12-22, the developer: the app is planned next ("Plan it next"), ahead of design 33.
- 2026-12-22, the developer, on the first drawings: what is Runs' third panel for → it goes, a Run opens in place; Watch's foremen take the prototype's job cards; too congested → padding in the panels and groups set apart ("Room to breathe"), Watch one view at a time.
- 2026-12-22, the developer, on the redrawn pages and the preview: "Layout is right". The layout of [01](01_Pages.md) is settled; U1–U6 are not answered by it.
- 2026-12-22, the developer: "seems right, make it, refinement will come as i see it myself in terminal". U1–U6 all (a); built through without the two stops.

## Progress

Written 2026-12-22; Runs and Watch redrawn the same day from the developer's comments, with a preview to click through (made-up data, in the forge's scratch, not in git). The layout is approved. Next: the gate's answers, then an implementation round, on the developer's order, after round 67.
