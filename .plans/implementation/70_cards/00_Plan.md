# Round 70 · Cards: what goes where, and cards as points

Stage 3 of [work](../../../docs/rules/work.md). Source: I-352, I-354, I-355, I-356, from design 35's viability check and the developer's words of 2026-12-25. Ordered as a plan of its own the same day. **Written 2026-12-25; not started: it waits for the developer's order to build.** It needs nothing of the editor's plan, and may go before it.

A card is what a tool reads: Pythia's `.cmnd`, Herwig's `.in`, a script or a tree. Heimdall puts one together from the base cards, the point's quantities and its own lines.

## What it gives

```toml
[tools.pythia]
card = "common.cmnd"                 # every point's; may be left out

[quantities.setup]                   # a point's own card, or several
to     = { "pythia/card" = true }
points = [
  { tag = "monash", value = "monash.cmnd" },
  { tag = "soft",   value = ["soft.cmnd", "no_mpi.cmnd"] },   # read in this order: the later wins
]

[quantities.ptmin]                   # where a quantity's line stands
to      = { mg = "ptj", pythia = "PhaseSpace:pTHatMin" }
gravity = 2                          # or { mg = 2, pythia = 0 }
```

And four silent mistakes end: a tune or an `include` that overrides the point's own settings, a `/* … */` block read otherwise than its writer meant, a Whizard base card that replaces a quantity's value, and an order in a script that nobody could change.

## The gate (2026-12-25)

| | Decided | By |
|---|---|---|
| C1 | a card with a line beginning `/*` or `*/` is refused, naming the line (I-352) | the developer |
| C2 | position is the quantity's: `gravity`, an integer, 0 when left out, negative rises, higher settles; one number, or one a tool (I-356) | the developer |
| C3 | a quantity's value may be a card, or a list of cards (I-355) | the developer's idea; the spelling `"pythia/card" = true` recommended, not objected to |
| C4 | `include`: Pythia's own `tunes/…` and `setups/…` allowed and read early; a file of the user's refused, naming `card = [ … ]` (I-354) | recommended, not objected to |
| C5 | a comment `heimdall: settings` in a script's base card says where the point's lines go | recommended, not objected to |
| C6 | a list of cards is read in the order written: `[A, B]` is not `[B, A]`, in a quantity's value and in `[tools.x].card` alike | the developer |

**Assumptions that stand unless corrected:**
- A quantity's card is read after the table's own cards; the point's other quantities win over both.
- Points whose card has `Vincia:Tune` or an allowed `include` get a new identity and rerun. No other point does.
- Nothing is rebuilt, nothing is downloaded, no work dir is written, nothing is pushed.

## Found while planning (at `a80f5805`)

- **Only Pythia's card has a "goes first" list.** `cards.final` returns a `sequential` card before it looks at `leading` (`final`, `core/tools/cards.py`), so a folder that gives one is ignored without a word.
- **A quantity's lines are sorted by name** in all three ways of writing a card: `cards.final` (free), `cards.merge` (sequential), and `sorted(overrides, …)` before a `render.py` (`tools_argv._render`).
- **But not a particle's.** In Pythia, `23:…` lines keep the order written, so the point's come in the errand's order of quantities.
- **A Whizard base card silently beats a quantity.** Its script runs after the point's lines, and only the names in `owned` are refused. With `mW = 80.4` in the base and a quantity at 81, the card reads `mW = 81.0`, then `mW = 80.4`. Whizard was not run; its folder's own docstring says the later assignment replaces the first.
- **`"pythia/card" = true` is refused today** (`target 'pythia/card' is an analysis option: give its name in key`), so no errand changes meaning.
- **An `Override` is unpacked as three** by all three `render.py` and by tests: a fourth field breaks them. Gravity orders the list before it is handed over, and is not in it.
- **A baseline copies every field of `Tool`** (`serials._tool_part`, `dataclasses.asdict`). A field added to `Tool` gives every Run a new number. Nothing here adds one.
- **Four places take `step.card_base` for "what every point has",** which a point's own card would break: `<tag>.base.<ext>` holds the first point's cards; `provenance`'s `base_cards` reads the first point alone; `point.toml` would not name the point's card; a fixed quantity's card is in the baseline by its name, not its text.
- **An import makes card paths absolute** by the schema's `path` mark (`config_imports._rebased`), which a quantity's rows do not have.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P0](P0_ground.md) | the state before: every fixture's identities and baselines | the record is written | the stack build on this PC done | XS |
| [P1](P1_pythia.md) | Pythia's card: what leads, what is refused | its tests; the golden identities unchanged | P0 | S |
| [P2](P2_gravity.md) | `gravity`, the marker, Whizard's base | its tests; every fixture card byte for byte | P0 | M |
| [P3](P3_card_points.md) | a card as a point | its tests; every fixture baseline as before | P2 | M |
| [P4](P4_close.md) | live doc, generated pages, the suites, hand-over | the fast, then the slow suite | P1–P3 | S |

P1 and P2 may change places. P3 uses P2's gravity to order two quantities' cards.

## How a step is done

1. A test that fails on the old code, then the code, then the step's named check, then the commit, with its part of `docs/live/cards.md` in it.
2. **Every check runs** from the repo's root with the stack loaded (`source gjallarhorn.sh`), under `taskset -c 0-5 nice -n 10`, once `pgrep -af pytest` shows no other session's.
3. Commits stage named paths. Other sessions' changes are in this tree (`recipes/`, `env/`, `docs/MAP.md`, `docs/html/pages.js`, `tests/recipes/`): leave them.

**Stop rule.** A check that fails outside the step's scope gets an entry in `Implementation_Issues.md`, with its output; the step is `blocked` and the next that does not need it goes on. **One failure stops the round:** a golden identity or a P0 baseline that moves for a fixture point. That is never regenerated: report it and wait.

## Decision log

- **Gravity is not in the identity by itself.** It changes the order of a card's lines, and the card is hashed. So a gravity that moves nothing reruns nothing.
- **Pythia's `leading` comes before any gravity,** a negative one too: a tune read after a quantity would replace its value.
- **In Pythia's card gravity counts against the base card's settings too,** which are 0, since that card is sorted whole. In a script it orders the point's lines among themselves; the base stays as written.
- **A compound quantity's gravity is all its fields'.** I-356 said a field may have its own; a field is bound by `{ tool = "key" }` alone, and no case asks for more.
- **The marker is for `sequential` cards** (Herwig, Delphes, and folders like them). Pythia's card has no places, Sherpa's is a tree, and MadGraph's base is another file than its point card. Whizard's lines must come first (P2.4).
- **A list of cards is never sorted, and nothing is dropped from it (C6).** Where two cards set the same thing, the later wins, so the order is physics. In Pythia's card two that share no setting give one final card either way, so one identity: the order made no difference there. In a script the order always shows.
- **Two quantities may each give one tool a card:** read by gravity, then by name.
- **The tool lists `first` and `last`** were weighed and dropped for C2.

## Always / Never

- **Always:** a refusal names the file and the line, and says what to write instead.
- **Always:** what Heimdall knows of Pythia's `include` and `/*` is said in Pythia's `tool.toml`, never in `core/`.
- **Never** a field on `Tool`, a key in `identity_parts`, or an edit of `tests/golden/identity_parts.json` or `tests/reference/`.
- **Never** a fixture errand changed for this: each test writes its own in scratch.

## The ledger

| Item | Where |
|---|---|
| I-352 `/* … */` refused | P1.2 |
| I-354 `include`; `Vincia:Tune` | P1.1, P1.3 |
| I-354 `Init:plugins`, may need to lead | Postponed: a setting read before its plugin is refused by Pythia, so it is loud; no case |
| I-355 cards as points; the baseline (V322); `[writes.<tag>]` (V325); a `render.py` that takes one base card | P3.1–P3.5 |
| I-356 `gravity`; a `sequential` folder's `leading`; the marker | P2.1–P2.3, P2.5 |
| I-356 `[tools.x].settings`, a place of its own | Closed: gravity 0; a setting that needs a place is written as a quantity with one point |
| I-356 a particle's lines | P2.2 |
| found here: Whizard's base beats a quantity | P2.4 |
| a compound quantity with a card for a field | Postponed: a second card says the same |

## Progress

- 2026-12-25: written. Next: the developer's order, then P0.
