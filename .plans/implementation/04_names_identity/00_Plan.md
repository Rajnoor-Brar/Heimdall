# Round 04: a Run's folder named by its appendixes, inert card keys, and `{prepared}` as a token

Stage 3, for an agent that cannot ask. Written 2026-11-30 from the [config forms design plan](../../design_plans/14_config_forms/00_Plan.md), against `aa09b36`. It is the last of that plan's rounds 01–04. **Built only on the developer's order, after round 03's close.** P2 changes identities, as Q12 approved. Its first step stops for the developer's yes all the same, because the invariants ask before an identity change.

## The gate

These answers of the design plan apply:

- **Q9, as amended 2026-11-30:**
  - `prefix` and `suffix` are the **appendixes**: lists of quantities whose tags name a Run's folder, `<prefix tags>_<folder>_<suffix tags>`. `serial` and `events` are honorary quantities.
  - The defaults are `prefix = ["serial"]`, and `suffix = ["events"]` when `events` is a list. They give today's folders.
  - A quantity is in one appendix or neither. Named in both, it goes in `suffix`.
  - `serial` is optional. With no serial named, a configuration has one Run folder and behaves as a set serial does.
  - A quantity that varies in the configuration is skipped, and `--plan` says so.
  - Folder names alone, form A: no Run axis.
- **Q12:** inert keys are built in this round with I-135, in one identity change. The points holding display keys generate again when next asked for.
- **Q13:**
  - `tool.toml [card] inert` holds fnmatch patterns, beside `owned`.
  - Pythia's list is `["Init:*", "Next:*", "Print:*", "Stat:*"]`, each group checked against the stack's settings index. `Check:*` stays out.
  - The written card keeps the inert lines, and the identity leaves them out.

**Assumptions written for this round** (each from the code, below):

1. **The folder is built in one place.** `Configuration` gains `prefix` and `suffix` (lists of names, resolved at load), and `tools_point.location` becomes `name_of(configuration, serial)`: the appendixes' tags joined by `_` around `configuration.folder`.
   - An `events` list no longer writes `<folder>_<count>` into `folder` (`config_model.py:62`). The count is the default suffix's tag.
   - So `configuration.folder` is the bare label, and every reader of the built name calls `name_of`.
2. **A fixed quantity's tag** is the tag of its static value (`quantities.static_values`). A quantity named in an appendix with no fixed value and no sweep is refused: it names no tag.
3. **The serial is recorded.** points.json's run section and the `run-started` event gain `serial` (an int, or absent). The five parsers (below) read it from there. Each also reads an old record's folder name, as today, when the field is absent, since `runs/` and records are never rewritten.
4. **`serials_taken`** lists folders by the configuration's own pattern: the appendixes' tags with `serial` as `(\d{2,})`, every other tag escaped. `house_clean.older_serials` uses the same pattern, from one function `tools_point.name_pattern(configuration)`.
5. **No serial named** sets `serial_auto = False` and `serial = None`. The refusal for a Run made from other inputs is the one a set serial gives today. Its hint names `prefix = ["serial"]`.
6. **One count tag.** `plotdoc.count_tag` is deleted, and its callers use `config_model.count_name`. The two differ only past three significant digits and on non-round counts. P1.1 counts the written documents first (read only).
7. **Inert keys leave the identity only for the append style.** The render style's card is the plugin's whole text (`tools_argv.py:143-144`), with no key the runner parses. A folder of the render style declaring `inert` is refused by `tools_folders`.
8. **I-135's token.** `_portable_parts` (`tools.py:341`) writes the prepare step's `.cache/` path as `{prepared}`, as it writes `{out}` and `{res}`. Sherpa's, Herwig's and MadGraph's identities change once.

## Found while planning (at `aa09b36`)

- **The folder:**
  - `tools_point.location(serial, name)` is `NN_<name>` or `<name>` (`tools_point.py:184-185`);
  - `run_dir` puts it under `<A>/<run_folder or errand.name>` (`:188-192`);
  - an `events` list expands to configurations keyed `<name>_<count>`, with folder `<folder>_<count>` (`config_model.py:47-70`).
- **The five parsers of the serial:**
  - `serials_taken` (`tools_point.py:195-205`), by the regex `(\d{2,})_<folder>`;
  - `house_clean.older_serials` (`house_clean.py:35-46`);
  - `session_plan.py:183`, the plan's head line;
  - `runs_recorder._record_serial` (`runs_recorder.py:126-139`), from the event's `record` path;
  - `plotdoc.run_label` (`plotdoc.py:683-688`), from the folder's leading digits.
- **Two count tags:** `count_name` (`config_model.py:37-44`, three significant digits) and `count_tag` (`plotdoc.py:698-704`, exact to a tenth of the unit, else the bare number).
- **The clash check** is `config._shared_folders` (`config.py:41`, called at `:99`).
- **The schema:** `[errand.serial]` is at `run.toml:107`, and `[cfg.serial]` at `:288`. Neither has `prefix` or `suffix`.
- **The card's identity:**
  - the append style: `step.identity_parts["card"] = cards.write(cards.merge(step.card_sources, rules), rules)` (`tools_argv.py:126`);
  - the render style: `step.card_lines` (`:143-144`);
  - the written card: `cards.final(merged, …)` (`:416`);
  - the sidecar: `cards.sidecar(merged)` (`:420`), for `order = "free"`.
- **Tool folder keys:** `tools_folders.FOLDER_SECTIONS["card"]` (`tools_folders.py:20-22`). Pythia's `owned` is at `framework/tools/pythia/tool.toml:26`.
- **Display keys in the tests:**
  - `tests/fixtures/work/configs/Demo/ep.cmnd` and `ep_validation.cmnd`;
  - `tests/fixtures/expected_cards/pythia_ep.cmnd`;
  - `tests/golden/identity_parts.json`.

  `tests/reference/legacy_run/ep.cmnd` holds them too, but `tests/reference/` holds yoda files and counts, compared by events. It is not regenerated (invariants) and needs no change: the inert lines stay in the written card.
- **The cost** (read only, 2026-11-29): 4,749 of work dir 1's 5,810 recorded points hold display keys. Old Runs stay drawable (V158), and nothing is redrawn.
- **I-135** (`Issues.md`): `{prepared}` is in the argv of `sherpa`, `herwig` and `madgraph`, and `_portable_parts` writes only `{out}`, `{res}` and the known roots.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_appendixes.md) | one count tag; the serial recorded; appendixes | the defaults give today's folders; `prefix = [], suffix = ["serial", "pdf"]` gives `<folder>_NN_<tag>` and auto-serial finds it; no serial gives `<folder>` and one Run | none | L |
| [P2](P2_inert_identity.md) | inert keys; `{prepared}`; the golden file | two plans differing in `Next:numberShowEvent` have one identity; a moved `.cache/` changes none | P1, ⏸ P2.1 | M |

⏸ **One pause, at P2.1:** before any identity code changes, the step writes in `Implementation_Notes.md` which golden entries will move and why, and waits for the developer's yes. P1 needs no pause: it changes no identity (a folder's name is location, never identity, V45).

## How a step is done

As [round 01's](../01_runs_assignments/00_Plan.md#how-a-step-is-done). Besides: `tests/golden/identity_parts.json` is regenerated only at P2.4, by its own test's regenerate path (`grep -n "REGEN\|regenerate" tests/runner/test_identity_golden.py`), and the diff is read entry by entry.

## The stop rule

As round 01's. Before P2.4, a check that shows a moved identity is `blocked` at once. At P2.4, a golden entry moving that P2.1's note did not name is `blocked`.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| where the folder is named | `tools_point.name_of`, one function | five parsers grew from five builders |
| `configuration.folder` | the bare label; the count goes to the suffix | otherwise `events` would be named twice under `suffix = ["events"]` |
| the serial's source | the record (`serial` in points.json and the event), the folder name for old records | Q9; records are never rewritten |
| the count tag | `count_name` | it names folders already; changing the folders' tag would move Runs |
| inert under the render style | refused | the runner does not parse that card |
| I-135 | with inert, one identity change | Q12 |

## Always / Never

- **Always:**
  - the defaults give byte-for-byte today's folders, for each fixture configuration (P1.3's test);
  - an old record with no `serial` field reads as before.
- **Never:**
  - rename a Run folder on disk;
  - rewrite a record, `runs/`, or a plot document;
  - change `tests/reference/`;
  - regenerate the golden file before P2.4.

Round 01's Never list holds besides.

## The ledger

| Source item | Home |
|---|---|
| design plan P7 (suggestion 5), Q9 as amended | P1.1–P1.6 |
| design plan P8 (suggestion 7), Q12, Q13 | P2.1–P2.5 |
| I-135 | P2.3; the close deletes it |
| the glossary's "appendixes" | P1.6 |

## Progress

- 2026-11-30: written, not started.
- 2026-11-30: P1 done (P1.1–P1.6): the defaults give the 46 fixture configurations' folders of 19b63c5. The name is built in `config_model.name_of`, not `tools_point` (the rank rule: `config_imports` needs it). Found: `house_status` shows a registry entry as `NN_<key>` (P1.4's log). Next: P2.1, which stops for the developer's yes.
- 2026-11-30: P2 done (P2.1–P2.5; the developer's yes, and `{prepared:<tag>}` for another step's prepare dir). Round 04 built, awaiting review. Fast suite: 3268 passed, 3 skipped. Slow suite, alone: 184 passed, 1 failed, `test_p_at_a_live_drawing_pauses_nothing_and_says_so` timing out, which is I-202 (open, older than this round).

