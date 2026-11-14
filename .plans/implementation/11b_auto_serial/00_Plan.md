# Implementation round 11b: the question of a Run with other points; readers by baseline; `clean`

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-14, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 11](../../design_plans/11_auto_serial/00_Plan.md), its [Functional](../../design_plans/11_auto_serial/Functional.md) §2 (`--why`), §2a, §5, §6, [Design](../../design_plans/11_auto_serial/Design.md) P3a, P4, P5, and [Implementation](../../design_plans/11_auto_serial/Implementation.md) steps 2.4, 3.1 and 4.1. [Round 11a](../11a_auto_serial/00_Plan.md) built the baseline, `config/` and `serials.choose`; [round 12](../12_phases/00_Plan.md) built `configure()` and `commit()`, where the question is asked. Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| S13–S18 | the question, its answers, removal, when it is asked, no terminal, queued and swept | answered 2026-11-14 |
| S1, S2 | readers | the matching Run, else this file's last, with one line (2026-11-14) |
| S3 | what differs | `--why`'s, not by default (2026-11-14) |
| S5 | `clean` | keeps the `logs/` of older serials of a planned label (2026-11-14) |
| A1 | approval of design plan 11 | asked at round 11a's gate; this round is its second half |
| A3 | the real configuration the ⏸ shows | yes (2026-11-14): A2's copy in `forge/scratch/11a/configs/`, reused |

**Assumptions that stand:**
1. Round 11a's R7 line ("a new serial (round 11b asks)") is replaced by the question; nothing else of 11a's rule changes.
2. Removal (S14) touches only the matched Run: a library entry is never deleted.
3. No identity changes; no work dir written.

## Found while planning (verified at `e6c695a`)

- **The question's answers travel in the worker's argv** (Design P3a), and round 12 adds `--configured <id>` to that argv. → R2: `--overwrite`, `--new-serial` and `--serial-seen` are three more of the same, parsed by the run parser, suppressed in help but for the two a user types.
- **`input()` is how the runner asks today** (`cli.py:2747`, `:2753`, `heimdall clean`), on `sys.stdin.isatty()`. A pty test of `heimdall run` exists nowhere in `tests/` (`grep -rln "pty" tests`); → R3: the test drives `serials.approve` with a fake stdin of the real type (`io.StringIO` with `isatty` returning True), and one integration test runs the command under `script -qc` if it is on the machine, else the log says it was not run.
- **Readers of the newest serial** are `cmd_plot` (`cli.py:2082-2085`) and `plotdoc.sibling` (`plotdoc.py:94-95`), each with `serials_taken`'s max. `results.manifest` and `results.load` (`results.py:56`, `:62`) and `runs` (`:82`) build the folder from `run_folders`. 2.1 greps `serials_taken` and `run_dir(` for the rest, each named in the commit.
- **`heimdall diff` reads `points/<name>/identity.json`** (`diffcmd.py:97-100`). → R6: `config/<point>/point.toml` first.
- **`clean`'s older-serials case** is `house.py:1166-1169` (another configuration's `logs/`, "its working folders only"), where a folder of a planned label's older serial is "another".
- **`results` cannot plan:** it runs where a tool may not be installed. Design P4's fallback (take `exe_sha256` from the newest Run's `baseline.toml` when the executable is missing) is R5.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | rounds 11a and 12 closed; the fast suite's counts | rounds 11a, 12 | XS |
| 1 | [The question](P1_question.md) | Functional §2a: each key; no terminal; the flags; `--detach` asks first; removal; a changed Run refused | 0 | M, 1.1 ⏸ |
| 2 | [Readers, `--why`, `diff`](P2_readers.md) | Functional §5; `--why`'s nearest; `diff` of a failed point | 0 | S, 2.1 |
| 3 | [`clean`; the round's end](P3_clean.md) | an older serial keeps its logs; live doc; full suite | 1, 2 | XS, 3.1 |

Frontier: 1 and 2 after 0, in order (both edit `cli.py`); 3 last.

**Milestones.** ⏸ after 1.1: the prompt on A3's configuration in scratch, shown in this log, then stop (or, under a standing order to run through ⏸, go on).

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/auto-serial.md`, begun by 11a.
- **Mark the source** with ` · closed <step>`.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | Where it is asked | `serials.approve(args, errand, configured)` inside round 12's `configure()`, once a configuration, after `serials.choose` and before `commit`; a sweep asks every configuration's in turn, and `q` on any cancels the sweep (`not run: cancelled`, exit 0) | S15, S18; Design P3a |
| R2 | The answers in argv | `--overwrite` and `--new-serial` on `heimdall run` (help: "answers the question a Run with other points asks"), refused together and with an integer `serial`; `--serial-seen <sha16 of the Run's sorted point names>` suppressed in help; the worker, given an answer, compares `--serial-seen` with the Run now and refuses on a difference: `serial: 03_default changed since it was configured: heimdall run <config> asks again` | S15 |
| R3 | The prompt | Functional §2a's text exactly; lists cut at 4 names then `… (N)`; a pooled/own/complete breakdown for fewer; `input("[o/n/q] ")`, re-asked on anything else; Ctrl-C and EOF are `q` | Functional §2a |
| R4 | No terminal | `sys.stdin.isatty()` false and no flag: `n`, with Functional §2a's log line | S16 |
| R5 | Removal | `serials.remove_points(folders, names)`: per name, `library.unlink` (a new function: the Run's two links removed, never their target) for a pooled point, else `shutil.rmtree` of its records, results and logs; `config/<name>/` removed; `points.json` rewritten without it by `record.write_atomic`; run in `commit`, before execution; the plot documents and `statistics/` remade by the run's plot stage | S14; Design P3a |
| R6 | Readers | `serials.resolve(errand, configuration) -> int \| None`: the matching Run, else the newest Run whose snapshot's `config` equals `record.config_name(errand)` with the line `<cmd>: no Run of <label> has this baseline; drawing <R>, where this file last ran`, else None (today's refusal); called by `cmd_plot`, `plotdoc.sibling`, `results.manifest/load/runs` and every caller the grep finds; `results` prints nothing and takes a missing executable's sha from the newest `baseline.toml` of that tag | S1, S2; Design P4 |
| R7 | `--why` | when no Run matches: the nearest by count of differing top-level parts of `baseline.toml`, `serial: no Run of <label> has this baseline; nearest <R>: <parts>`; ties to the newest | S3 |
| R8 | `diff` | `diffcmd._identity` reads `config/<point>/point.toml` (and its card files) first, `points/<name>/identity.json` for a Run without them | Functional §4 |
| R9 | `clean` | in `house.clean_targets`, a folder `NN_<label>` under the same `<A>/<E>` as a planned configuration of that label keeps its `logs/`; the listing says `kept: logs of N older Run(s) of planned configurations` | S5 |

## Always / Never

- **Always:** the question asked before anything detaches or queues; a library entry kept.
- **Never:** a question asked by a worker; `--points` deciding what the Run holds; a work dir written.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | (log only) |
| 1.1 | done ⏸ (shown in its log; the standing order: go on) | 2de74c5 |
| 2.1 | done | 0c8b379 |
| 3.1 | done | (this commit) |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §2 | `--why`'s nearest | 2.1 (R7) |
| Functional §2a | the prompt, `o`/`n`/`q`, one list, what is compared, changed points listed | 1.1 (R3) |
| Functional §2a | removal, pooled and own | 1.1 (R5) |
| Functional §2a | when; the worker refuses a changed Run | 1.1 (R1, R2) |
| Functional §2a | no terminal; the flags | 1.1 (R2, R4) |
| Functional §2a | queued and swept | 1.1 (R1), through 12's `configure` |
| Functional §4 | `diff` reads `config/` | 2.1 (R8) |
| Functional §5 | readers; `results.load` plans nothing | 2.1 (R6) |
| Functional §6 | `clean` | 3.1 (R9) |
| Implementation 2.4, 3.1, 4.1 | | 1.1, 2.1, 3.1 |
