# Round 05: the command line's shape

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), file 02 (2.4, 2.6, 2.7's table), with 7.5, 7.6 (`--set`, `--plain`/`--json`), 8.1 (AE and AER, G3), 8.2 (`-D`), 8.3 (`--points`), and the issues I-35, I-37, I-70 (`--keep`, `--plain`) and I-71. Written 2026-11-16 against `fc70439`. Rounds 01, 03 and 04 change `cli.py` before this one, so each step names functions, not lines; any line given is at `fc70439`. **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 04's close.

## The gate

From the index:
- **Q2.1:** `doctor` and `make` go. `image` stays, because the command set of the audit's 02 keeps it, so I-71's `image → stack image` is declined.
- **Q2.4:** `--plan` for every look and `--yes` for every confirm, with `--dry-run` and `--apply` gone. I-36's `heimdall plan` is superseded (N6).
- **Q8.2:** `-D KEY=VALUE`.
- **G3:** AE and AER.
- **G5:** the rewrite of `[heimdall.<command>]` keys.
- **N7:** an old job's command line is refused, not translated, as round 04 built it.
- **The standing decision of 2026-10-25** (`Issues.md`'s header): `--logs` and `--journal` stay as shorthands of `--keep`.

## Found while planning (at `fc70439`)

- **`cli.py` declares overrides 7 times:** `--set` at `:87`, `:147`, `:156`, `:229`, `:268`, `:276` and `:373`, each with its own help. `rank --set SET` (`:162`) picks a statistics set.
- **A look without writing has three names:**
  - `--dry-run` on `run` (`:63`, an alias of `--plan`), `report` (`:203`, an alias of `--list`), `clean` (`:267`), `library` (`:349`), `cluster` (`:379`) and `build` (`:428`). There are also `deck`'s, `records`' and `migrate`'s (`:192`, `:235`, `:258`), which round 03 deletes;
  - `--list` on `report` (`:203`) and `recognise` (`:449`), and `deck`'s and `migrate`'s (gone in round 03);
  - `--apply` (`:257`) is migrate's, gone in round 03.
- **The confirms are already one:** `--yes` on `clean` (`:269`), `library` (`:348`), `setup --refresh` (`:397`) and `bifrost` (`:469`). `image` asks nothing. `clean` refuses a non-terminal with a hint that names `--dry-run` (`cmd_clean`, `:3346`).
- **`--plain` already works anywhere:** `parse` strips it from any place in argv and sets it for every command (`:3826-3827`). Yet `run` (`:104`), `reproduce` (`:263`), `watch` (`:282`) and `runs` (`:324`, "no colour or links") declare it again.
- **`--json`** is on `rank` (`:172`), `show` (`:339`) and `diff` (`:358`), and none of the listings has it.
- **`--keep WHAT`** is already one flag on `run`, `plot` and `cluster` (`:111`, `:144`, `:375`), with three helps. `--logs` and `--journal` are run's shorthands (`:107`, `:109`).
- **`_main` dispatches** by 42 `if args.command ==` branches. `cli.py` reads its options through 143 `getattr(args, …)` and forges `argparse.Namespace` 10 times (`grep -c`, 2026-11-16; the audit counted 126).
- **The machine commands:**
  - `doctor` (`:399`) and `status --stack` (`:230`) duplicate `stack doctor` and `stack status`, which `cmd_stack` already handles (`:4138`). `stack` is in `PASSED_ON` (`:3806`), which `parse` hands with its rest to the runner's handler;
  - `make` (`:430`, `cmd_make`) runs `make -C <root> <goal>`, which `build TARGET` already does (`cmd_build`), with `-j`.
- **What a file may set** (`PREFERENCES`, `:3852`): `rerun`, `wait`, `detach`, `plain`, `journal`, `logs`, `keep` and `queued_to` (`replot` is gone in round 04). `set` is `UNFLAGGED`, and `dry_run` is a `NOT_PREFERENCES` mode. So a file holds none of this round's renamed options, and P6's rewrite is expected to find nothing.
- **I-36 against Q2.4:** I-36 (decided 2026-10-25) is a `heimdall plan` command replacing `run --plan`. The newer Q2.4 keeps `--plan` as the one look on every command, and the command set of Q2.1 has no `plan`. N6 settles it for Q2.4.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 one override, one keep, one plain](P1_options.md) | `-D` declared once; `rank --sets`; `--keep` the one keep; `--plain` only global | round 04's close | S |
| [P2 one look, one confirm](P2_look_confirm.md) | no `--dry-run`, no `--apply`; `--list` only lists; `--plan` and `--yes` alone | P1 | S |
| [P3 the words of a target](P3_targets.md) | every target's metavar is `JOB`, `AER`, `AE`, `AE\|AER` or `CONFIG` by G3's rule; `--points` filters everywhere | P2 | M |
| [P4 the machine commands](P4_machine.md) | `doctor`, `make` and `status --stack` gone into `stack` and `build` | P3 | S |
| [P5 a request, a session, a table](P5_session.md) | `RunRequest`; `session.py`; `_main` a table; `getattr(args` under 10; `--json` from one renderer | P4 | L |
| [P6 the rewrite](P6_rewrite.md) | `[heimdall.<command>]` keys in today's names, or nothing to rewrite | P5 | XS |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **The live doc** is `docs/live/cli-shape.md` (`id: live-cli-shape`, `affects: everyday, tools-overview, glossary`, issue `I-71`).
- **The parser changes in every step,** so every step regenerates and runs `tests/runner/test_docs.py` and `tests/runner/test_complete.py`.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| `-D` | `-D KEY=VALUE` and `--define KEY=VALUE`, `dest="overrides"`, declared once by `add_overrides(parser)` | Q8.2; a long form for scripts, one help |
| `rank`'s set | `--sets NAMES`, as `plot` and `stats` take it | 8.2 |
| `--plan` on a command that asks | says what it would do and asks nothing. `--yes` does it without asking. Each default stays as today: `clean` asks, and `library` only says. `--plan` with `--yes` is refused | Q2.4; a rename changes no behaviour |
| `report --list` | becomes `report --plan` (what it would build). `--list` stays only on `recognise`, which lists | 2.4: `--list` only lists |
| `--plain` | the top parser's only. A command's `--plain` is deleted, and `heimdall run X --plain` still parses, because `parse` takes it anywhere | I-70 |
| `doctor` | `stack doctor` with the same options (`--quick`, `--record`, `--matrix`) | Q2.1, I-71 |
| `status --stack` | `stack status` | I-71 |
| `make <path>` | `build <path>`: `build` with a target makes that one source, `build` alone builds everything | Q2.1, I-71 |
| `RunRequest` | a frozen dataclass in `runner/request.py` (rank 1), built once by `RunRequest.of(args)`, holding every field the run path reads | I-35 |
| `session.py` | rank 4: `build_plans`, `run_one`, `_runs`, and the queue's commands left in `cli` by round 01. `cli` parses, dispatches and prints | I-35, and round 01's note that the commands move with it |
| `--json` | one renderer, `house.render(rows, columns, json=False)`, used by `status`, `runs`, `ls`, `library list`, `tools` and `stack status` | I-37; `show`, `diff` and `rank` keep theirs |

## Always / Never

- **Always:** a renamed option is unknown under its old name (scorched earth), and `test_complete.py` proves TAB offers only the new one.
- **Never:**
  - keep an alias for an old spelling, other than the standing `--logs` and `--journal`;
  - change what a command does in the same step that renames it.

## Progress

| Phase | Status |
|---|---|
| P1 | done |
| P2 | done |
| P3 | done |
| P4 | done |
| P5 | done |
| P6 | done (54b773c): nothing to rewrite; work dir 1: 7 comment lines by hand |

## The ledger

| Audit item | Step |
|---|---|
| 02 2.1, `doctor` and `make` | P4.1, P4.2 |
| 02, the command set it proposes (Q2.1): 30 commands and the aliases `watch` and `stop` | P5.3 (`test_the_command_set`) |
| 02 2.4 one verb, many spellings | P2.1, P2.2 (`migrate --apply` and `--list`: round 03's P5.1) |
| 02 2.6 the machine commands overlap | P4.1, P4.2 (`image` kept: Q2.1) |
| 02 2.7 `_main`'s chain | P5.3 |
| 07 7.4 `_main`'s 42 branches | P5.3 |
| 07 7.5 `getattr(args, …)`, forged `Namespace`s | P5.1, P5.3 |
| 07 7.6 `--set` seven times; `--plain`, `--json` per command | P1.1, P1.3, P5.4 |
| 08 8.1 AE and AER (G3); `rank --across`; no `RUN` metavar | P3.1 (the JOB half: round 01's P4.1; `[errand] run`: round 03's P2.3) |
| 08 8.2 `--set` two meanings | P1.1, P1.2 |
| 08 8.3 `--points` three meanings | P3.2 |
| I-35 `RunRequest` and a session module | P5.1, P5.2 |
| I-36 `heimdall plan` | superseded by Q2.4 (N6): the close removes it from `Issues.md` |
| I-37 `--json` | P5.4 |
| I-70 one keep, one plain | P1.3 (the stage selector was round 04's) |
| I-71 fewer commands | P4.1, P4.2, P5.3 (`image` declined: Q2.1) |
