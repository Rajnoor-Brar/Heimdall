# Round 37: command groups, and the archive

Stage 3. Written 2026-12-01 from [design plan 18](../../design_plans/18_command_groups/00_Plan.md) (approved 2026-12-01), against round 36's last commit. Built in the same session, on the developer's order ("okay to all, implement"); ordered ahead of rounds 25–35. No step pauses.

## The gate

Every recommendation of design 18's gate 2: `u-lib` holds the library's four actions as commands, plus `archive` and `reinstate` (Q1); the old names go in a round dated 2027-01-01 (Q2); `heimdall help stats` works (Q3); stable docs are respelled mechanically (Q4); folders for one's own utils are a later plan (Q5); archives are `.tar.gz` (Q6); what goes in and what is cleared, as Q7 and Q8; reinstating into a work dir whose A is not empty is refused, and configs that differ are put aside (Q9); the spellings as Q10.

**Assumptions written for this round** (not asked at the gate; the developer corrects any):
1. A hidden alias's `now heimdall …` note is printed only on a terminal, and never in a worker, so a script or a detached job's log is not filled with it.
2. A drawing job's stored argv takes the group form (`u-res stats …`). `runs.again` reads an old entry's bare `stats` as `u-res stats`, so `--again` and `--resume` of old entries keep working after the aliases go.
3. The groups' table is a new rank-0 module, `groups.py`, so that `runs` (rank 1) can read it.

## Found while planning

- **`cli_parse.parse` reads the command word itself** (`cli_parse.py:527`), then the command's own parser. A group is one more word read there. `args.command` stays the command's own name, so `HANDLERS`, `KEEPS` and `HEAD_TO_HEAD` don't change.
- **Every command's parser can stay in the one flat subparsers action:** the moved ones are taken out of its listing (`_choices_actions`), so the help and the generated docs don't list them, while `choices` still parses them. That is the hidden alias.
- **A stored argv is replayed** (`runs.again`, `runs.py`; `DRAWINGS = ("plot", "stats")`). See assumption 2.
- **The library's actions:** one parser with an `action` positional (`cli_parse.py:367`), and `cli_house.cmd_library` reads `args.action`.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_groups.md) | groups table, parse, aliases, help, completion, docs, `u-lib`'s commands, hints respelled | its tests; `grep` finds no old spelling outside the aliases | round 36 | L |
| [P2](P2_archive.md) | `u-lib archive`, `u-lib reinstate` | its tests on scratch work dirs | P1 | M |

At each phase's end, `tests/runner -m 'not slow'` runs. At the round's end, the fast suite runs, then the slow suite.

## How a step is done

As round 36. The live doc is `docs/live/command-groups.md`.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| an alias's note | on a terminal only | assumption 1 |
| stored argv | the group form; bare names read as their group's | assumption 2 |
| the table's home | `groups.py`, rank 0 | assumption 3 |

## Always / Never

As [design 18](../../design_plans/18_command_groups/00_Plan.md)'s.

## The ledger

| Source item | Home |
|---|---|
| design 18 P1 | P1 |
| design 18 P2 | P2 |
| design 18 Q5 (folders for one's own utils) | later plan (Postponed: not in this round, by the gate) |

## Progress

- 2026-12-01: written.
- 2026-12-01: P1 and P2 built. Checks: test_groups 28, test_archive 13, test_complete and test_one_cli updated; `tests/runner -m 'not slow'` before the archive tests: 17 failed, 3558 passed, of which 7 were this round's (test_image's passthrough, test_live's regex the `\b` missed, test_runs' alias helps ×5) and are fixed; the other 10 follow the developer's palette and style edits. Off-plan decisions: Implementation_Notes.
