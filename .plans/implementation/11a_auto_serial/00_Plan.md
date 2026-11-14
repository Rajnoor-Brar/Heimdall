# Implementation round 11a: a Run is its baseline; the Run's own record of what it was given

Status: planned 2026-11-14 against the code at `e6c695a`. Under way 2026-11-14: stopped at the ⏸ after 2.2.

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 11](../../design_plans/11_auto_serial/00_Plan.md), its [Functional](../../design_plans/11_auto_serial/Functional.md) §1–4 (the keys, the table of §2, the baseline, the `config/` layout; not restated here), [Design](../../design_plans/11_auto_serial/Design.md) P1–P3 and P3b, and [Implementation](../../design_plans/11_auto_serial/Implementation.md) steps 1.1, 2.1, 2.2, 2.3 and 2.5. The question (P3a), the readers (P4) and `clean` (P5) are [round 11b](../11b_auto_serial/00_Plan.md), after [round 12](../12_phases/00_Plan.md), whose `configure()` the question lives in. Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| S1–S18 | the rule, the records, the question, readers, `clean` | answered 2026-11-14 (design 00_Plan's table) |
| S8 | `auto_mode`'s default | `"append_last"`, inherited (2026-11-14) |
| A1 | approval of design plan 11 | yes (2026-11-14) |
| A2 | the real configuration the two ⏸ show | yes (2026-11-14): the 480-point configuration design 12 timed, its config files copied read-only into `forge/scratch/11a/configs/`, records empty; named nowhere in the repo |

**Assumptions that stand:**
1. No identity or seed changes. The baseline is a new hash beside `record.identity_parts`, which is not touched; `tests/runner/test_identity_golden.py` is in every step's check that edits `record.py` or `tools.py`.
2. A set integer `serial` is untouched: refused on a changed configuration, as today.
3. Between this round and 11b, a matching Run with other points goes to a new serial (R7), S16's answer with no terminal. Nothing is removed from a Run before 11b's question.
4. Real Runs gain their records only when the developer runs `heimdall records upgrade` per work dir (S12); the round's report names the command. Until then they match nothing, and `--plan` says so.
5. No work dir is written.

## Found while planning (verified at `e6c695a`)

- **11a needs 09's `library.own_folder`.** S7's own-folder case (Design P3) calls it; it is round 09's step 1.1. → this round is blocked by round 09.
- **`records upgrade` belongs here, not in 11b.** Once `_numbered` is gone (3.1), every Run made before this round matches nothing, so a run of a real configuration would open a new serial on each run until its Runs are upgraded. → 3.2 (design step 2.5) closes this round, and the round's report says to upgrade.
- **`write_snapshot` runs after the library links**, not before: `pool_points` at `cli.py:1659`, the snapshot at `:1668`. Design P2's "before any library link" needs the order changed. → R4: `write_given` is called, and the snapshot written, before `pool_points`; the snapshot's dropped-points note (`:1668-1671`) moves with it.
- **A run of its own snapshot writes no snapshot** (`record.py:735-736`: the errand file is under `config/`). Its `config/` holds the file being run, so `config/` cannot be swapped whole. → R5: `write_given` then writes `baseline.toml` and the point folders in place, and leaves `snapshot.toml` and `config/<A>/` alone.
- **`[cfgs.serial]` does not exist.** `[errand.serial]` (`schema/run.toml:130-134`, `type = "int"`, `inherit = true`) is the one key, and `inherit` lets a configuration set it. → R2: its type becomes `"int|table"`, a form the schema already uses (`str|table`).
- **`serial_auto`** is `form == 3 and inherited("serial") is None` (`config.py:1432`): only v3 files are numbered; a v2 file without a serial writes `<label>`. Unchanged; a table serial in a v2 file is refused.
- **The readers' max serial** (`cli.py:2082-2085`, `plotdoc.py:94-95`) is left as it is here; 11b's 2.1 changes it.
- **`_numbered`'s tests** are in `tests/runner/test_v3.py` (`:363`, `:377`, and the rest `grep -n "serial" tests/runner/test_v3.py` finds). `records upgrade`'s are in `tests/runner/test_migrate.py`. There is no `test_serials.py` or `test_records_upgrade.py`; 1.1 makes the first.
- **Point names are already refused when two would clash** (`test_v3.py:377-379`, "would both write …/NN_pdf", for folders). Design P2's clash with `snapshot`, `baseline`, `<tag>.base` or the Assignment is new; R6.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | rounds 02 and 09 closed; the fast suite's counts | rounds 02, 09 | XS |
| 1 | [The baseline](P1_baseline.md) | Design P1's check; the parts of a real config shown | 0 | M, 1.1 ⏸ |
| 2 | [The key and the record](P2_record.md) | both `serial` forms load; a planned run writes `config/` before any point runs or links | 1 | S + M, 2.1–2.2 ⏸ |
| 3 | [Choosing, and old Runs](P3_choose.md) | Functional §2's table; S7 in place; an upgraded Run is matched; live doc; full suite | 2 | M + S, 3.1–3.2 |

Frontier: in order. 2.1 needs only 0.

**Milestones.** ⏸ after 1.1 (the parts list of A2's configuration, printed in scratch, shown to the developer) and ⏸ after 2.2 (one point's `point.toml` and its card from it). Each: write the state reached in Progress, then stop. Under the developer's standing order for the session to run through ⏸ steps, show the file in the log and go on.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/auto-serial.md` (`affects: errand-file, results-python, housekeeping, identity`), begun at 1.1. 11b adds to it.
- **Mark the source** with ` · closed <step>` beside the design's headings and Implementation's steps.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- A test of `_numbered` that the new rule makes wrong is rewritten in 3.1, each change named in the commit; one the rule cannot explain is an Implementation_Issues entry and the step `blocked`.
- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The baseline | `framework/runner/serials.py`: `baseline_parts(errand, configuration) -> dict` (Functional §3's table, plain values, from what `tools.plan_point` reads before a point's values: `tools.py:917-951`), `baseline(...) -> str` (sha256 of `json.dumps(parts, sort_keys=True)`); a tool's executable's sha256 by `sha256_file`, cached by path and mtime; a chain chosen by a quantity lists every tool any value can choose | Design P1 |
| R2 | `serial`'s forms | `[errand.serial] type = "int\|table"`; a table's one key `auto_mode`, one of `"append_last"`, `"occupy_first"`, else refused listing both; `Configuration.serial_mode: str = "append_last"`; a table in a v2 file refused, naming `[errand] form` | Functional §1; Found while planning |
| R3 | `config/`'s writer | `record.write_given(errand, configuration, plans, into)`: `baseline.toml` (R1's parts and sha), `<tag>.base.<ext>` (`cards.write(cards.merge(base cards), rules)`, as `tools.py:1224-1230` merges, without the point's card), and a folder a point by its label: `point.toml` (Functional §4's fields), each tool's final card (`step.card_combined`) and config (`step.config_path`) copied. A point whose identity equals its old `point.toml`'s is copied from the old `config/`. Stages (`pre`, `post`, combined) alike | Design P2 |
| R4 | When it is written | in the run path, `record.write_snapshot` (with `write_given` inside its staging) is called **before** `pool_points` (`cli.py:1659`), so `config/` is in place before a library link; `--plan` and `--why` write nothing; a points-only cluster job writes nothing (its submission did) | Found while planning; Design P2 |
| R5 | A run of its own snapshot | `write_given` writes `baseline.toml` and the point folders into `config/` in place, each file by `record.write_atomic`; `snapshot.toml` and `config/<A>/` are not touched | Found while planning |
| R6 | Clashing names | at plan time, a point label equal to the Assignment, `snapshot`, `baseline`, or a `<tag>.base` is refused: `<point>: a point named <name> would clash with config/<name>: retag the quantity value <tag>` | Functional §4 |
| R7 | `serials.choose` | replaces `_numbered`; 1) the newest Run of the label whose `config/baseline.toml` sha equals `baseline(...)`; with other points than the config's (its `config/<point>/` names against `sweep.points`' names, never `--points`'): **until 11b, a new serial**, the line `serial: 03_default has this baseline, with other points (N more, M fewer): a new serial, 04_default (round 11b asks)`; 2) else a new number: `append_last` max + 1 over every folder of the label in `records/` and `results/`, `occupy_first` the least n ≥ 1 taken in neither. It sets `serial` and `serial_note`; one plan follows. Functional §2's lines | Design P3; Assumption 3 |
| R8 | S7 in place | after planning, a point whose identity differs from its `config/<point>/point.toml` is stale and runs as a stale point does; pooled: `library.link_into` replaces the Run's link (the old entry kept); own (`library.own_folder`): its records, results and logs removed before it runs, as `--rerun` removes them; the line `N point(s) changed inside 03_default: run again in place (a relinked, b overwritten)` at `--plan` and the run's start | Design P3 |
| R9 | No baseline yet | Runs of the label without `config/baseline.toml` are listed once at `--plan` and the run's start: `serial: 01_default, 02_default have no recorded baseline: heimdall records upgrade <A> records them` | Functional §2 |
| R10 | `records upgrade` | gains a step: for each Run without `config/baseline.toml`, loads its snapshot as `heimdall run <A>/<E>/<R>` does (`cli._record_config`, `:2948`), writes R3's files from that plan, with each point's identity read from its `identity.json` where one is reachable; a point with neither a snapshot plan nor an identity is left out and counted; `--dry-run` lists without writing | Design P3b |

## Always / Never

- **Always:** one plan a run, after the Run is chosen; `config/` files of the Run, never links; `--plan` writes nothing.
- **Never:** a change to `record.identity_parts` or a seed; a point removed from a Run (11b's question does that); a work dir written; a real study named in a test or commit.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | (log only) |
| 1.1 | done ⏸ (shown; the developer said go on) | 1c94358 |
| 2.1 | done | 1ee5895 |
| 2.2 | done ⏸ (milestone: one point's files shown in P2's log; stopped here for the developer) | (this commit) |
| 3.1 | not started | |
| 3.2 | not started | |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | `serial` an integer or `{auto_mode}`; inherited; a bad mode | 2.1 |
| Functional §2 | the table's rows; the match line; `--plan` | 3.1 |
| Functional §2 | S7's line | 3.1 (R8) |
| Functional §2 | no recorded baseline, named | 3.1 (R9) |
| Functional §2 | `--why`'s nearest Run | 11b, 2.1 |
| Functional §2a | the question, removal | 11b, 1.1; until then R7's new serial |
| Functional §3 | the baseline's parts | 1.1 |
| Functional §4 | `config/`'s layout, `point.toml`, inputs only, owned, clashing names, own snapshot | 2.2 (R3–R6) |
| Functional §4 | `heimdall diff` reads them | 11b, 2.1 |
| Functional §5 | readers | 11b, 2.1 |
| Functional §6 | `clean` | 11b, 3.1 |
| Design P3b, S12 | `records upgrade` | 3.2 |
| Implementation 1.1, 2.1–2.3, 2.5 | | 1.1, 2.1, 2.2, 3.1, 3.2 |
