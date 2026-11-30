# P8 · Inert card keys (suggestion 7)

## Wanted

A tool folder declares card keys, explicit or by pattern, that change only what the tool prints (Pythia's `Init:*`, `Next:*`, `Print:*`). Changing them changes no identity.

## Context

- **A tool's identity holds its final card's text**, comments gone (`tools_argv.py:126`, `step.identity_parts["card"]`). The seed basis is the generators' identity parts (`identity.seed_basis`), so a key out of the card's hash is out of the seed too.
- **The argv has the precedent.** `[command] display`: "argv pieces that change only how the tool prints its progress, appended after the identity took the argv: never in the identity" (V156, [tool-contract](../../../docs/stable/internals/tool-contract.md)).
- **Pythia's `[card] owned`** (`framework/tools/pythia/tool.toml:25`) names the keys the runner sets. Inert keys are another such list.
- **The cost, counted (read only):** of work dir 1's 5,810 recorded points, 4,749 hold display keys: `Init:showChangedSettings`, `Next:numberShowInfo`, `Next:numberShowEvent`, `Next:numberShowProcess` (4,749 each) and `Init:showMultipartonInteractions` (4,661). Work dir 2 has no records.

## What changing the identity does to those points

- Each gets a new identity, so a new seed and a new library key.
- **Old Runs stay drawable**: a member is drawn when its `.complete` holds the identity its points.json names (V158, `plot_data.drawable`). Nothing is lost or redrawn.
- **What generates again:** a new run of those configurations (into an old folder: "ran with other inputs"), and any library lookup of them.
- **A re-key that keeps the events** (rewrite `.complete` from `identity.json`, whose parts hold the card) is refused here. The events were made with the old seed, and the new identity derives another, so `heimdall reproduce` would no longer give the same events. The identity must stay what made the events.

## Decisions

**Q12, build and when:**

| | Form | For | Against |
|---|---|---|---|
| A | **build in round 04 with I-135** (recommended) | one identity change, not two; I-135 was waiting for exactly this | 4,749 points generate again when next asked for |
| B | an idea issue; build with the next physics change that reruns them anyway | no cost now | display keys keep splitting the library |
| C | build now, ahead of the wrap-up | soonest | out of the index's order; two identity changes if I-135 is not ready |

**Q13, where declared, and Pythia's list:**

- `tool.toml [card] inert`: fnmatch patterns on the key, beside `owned`. A tool folder of the user's own may declare its own. No errand-level override: an errand saying a key is inert would make physics depend on one file's claim.
- Pythia: `["Init:*", "Next:*", "Print:*", "Stat:*"]`. At the phase, each group is checked against the settings index of the stack's Pythia (`share/Pythia8/xmldoc`) for a key that changes events. `Check:*` stays out: it can reject events.
- **How it works:** the inert lines are written into the point's card as now, and left out of `identity_parts["card"]`. `cards/<tag>.json` marks them `inert`, and `--plan --card` shows them.
- **The golden identities** (`tests/reference/`) are a physics change by the invariants. The fixture cards are read at the phase: if no fixture holds an inert key, the golden file does not change. If one does, the change is named before the round runs (Q12 covers it).

## Check

`tests/runner/test_identity*.py`, `test_cards*.py`, and `tests/reference/`.

- Two plans differing only in `Next:numberShowEvent` have one identity.
- Differing in `PhaseSpace:pTHatMin`, they have two.
- The written card holds the inert line.
