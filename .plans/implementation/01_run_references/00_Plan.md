# Implementation round 01: run references, and `queued-to` in a file

Status: planned 2026-11-14 against `e6c695a`. Implemented 2026-11-14, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 01](../../design_plans/01_run_references/00_Plan.md), with [Functional](../../design_plans/01_run_references/Functional.md) (what the user types and sees, which this round never restates) and [Design](../../design_plans/01_run_references/Design.md). Where this file and a design file disagree, this file is the later decision, and [Found while planning](#found-while-planning-verified-at-e6c695a) says why.

The implementing agent cannot ask. Every decision is below. A surprise is handled by the [stop rule](#when-something-does-not-fit).

**Read in this order:** this file, then the phase file of the step in hand, and nothing ahead of it.

## The gate

| # | Question | Decided |
|---|---|---|
| Q2.6 | how a run is named | by its form alone: digits are the live `[N]`; `pid:N` or `p:N` is a process; `id:<t>`, or text holding a letter or a dash, is an id, whole or its tail (audit, 2026-11-13) |
| Q10.1 | `queued-to` in a file | `[heimdall.run] queued-to = N`, the existing option allowed in a file (2026-11-13) |
| Q10.5 | a key naming no live run | refused, naming the key and `--set heimdall.run.queued-to=false` (2026-11-13) |
| G1 | the order | this round first (2026-11-14) |
| A1 | approval of design plan 01 | yes (2026-11-14) |

**Assumptions that stand:**
1. No identity, seed, record format or `runs.VERSION` changes. Nothing is rebuilt.
2. No work dir is written. Every test uses `forge/scratch/` through the `HEIMDALL_*` variables.
3. `heimdall cluster` is untouched: it does not read `[heimdall.run]`.

## Found while planning (verified at `e6c695a`)

- **The relaunch strip is in `runs.again`, not at `cli.py:1130`.** `runs.again` drops `--queued-to` and its value (`runs.py:620, 624`). `cli.py:1130` is `queue_sweep`'s base argv. → the `--set heimdall.run.queued-to=false` of R5 is added in `relaunch_entry` (`cli.py:2226`), after `runs.again`, so all three relaunches get it from one place.
- **`false` is refused today for a non-switch option.** `_flag_value` (`cli.py:3248`) refuses a bool for an option that takes a value ("takes one value"). So `--set heimdall.run.queued-to=false` would fail. → R4: `false` is accepted for `queued_to` alone, meaning "not queued".
- **`check` and `status` need no pass-over line.** `status` has no `--queued-to` (FLAGGED reads only the options a command has, `cli.py:3227`), so the key never reaches it. `check` only validates (`cli.py:2117`). The design's pass-over list shrinks to `run`'s look modes: `--plan`, `--why`, `--show-config`, `--only plot` (`nothing_runs`, `cli.py:927`). → R6.
- **`act_on` builds `watch` and `stop` namespaces with `index=number`, an int** (`cli.py:2443, 2447`). Once `-i` takes text, it passes `str(number)`. → step 2.1.
- **`running_at(index, verb)` reads the index itself** (`cli.py:2204`) and its messages say `[index]`. → it takes the resolved reference (R3).
- **`runs --resume` and `resume_run` take an int** (`cli.py:279, 2286`). `resume_run` needs a paused run, and a paused run is live, so any form names it. → it goes through `run_ref`.
- **`complete.py` lists `watch -i`, `stop -i` and `runs --resume` as FREE** (`complete.py:66-67`), and `runs -i`, `--forget`, `--dispatch`, `--again`, `--resume-queue` complete as `run` (`:52`). → step 2.2 moves the first three to `run`, and adds `pid:` and `id:` to what `run` offers.
- **The worker gets the target's id on its command line** (`cli.py:1074`), so `config_flags` never applies the file's key in a worker (the command line wins, `cli.py:3337`). The key is read once, in the command typed. This matches Functional §2's "the index is read once".
- **No fixture's Assignment or errand name is all digits** (`find tests/fixtures -path '*configs*'`, nothing found). The positional rule needs no `./<digits>` escape in practice. The error for it is still written (R7).
- **One test calls `cli.entry_of`** (`tests/runner/test_queue.py:227`) and `running_at` (`:231-233`). They move with the rename in step 1.1.

## Execution map

Test command, from the checkout with the stack loaded (`source gjallarhorn.sh`): `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time. The fast suite is `tests/runner -m 'not slow'`.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts at `e6c695a` written down | none | XS |
| 1 | [The resolver](P1_resolver.md) | `run_ref` holds Functional §1's table; every `runs` option and `run --queued-to` uses it; no substring match | 0 | S, 1.1–1.2 |
| 2 | [`watch` and `stop`](P2_watch_stop.md) | `watch 2` follows `[2]`; `stop pid:N` = `stop --pid N`; TAB offers the forms | 1 | S, 2.1–2.2 |
| 3 | [`queued-to` in a file](P3_queued_to.md) | Functional §2's done-when; the live doc; the full suite; the round's report | 1 | S, 3.1–3.3 |

Frontier: one step at a time, in order. Every step edits `cli.py`.

**Milestones.** None mid-round. The round ends at 3.3 with its report.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The message ends with the `Co-Authored-By:` line of the model that did the work.
- **A test that proves a change fails on the old code first.** The step's log gives the failure's first line.
- **A fake has the real type:** a fake entry is a `runs.RunEntry`, a fake state a `runs.RunState`.
- **The live doc** `docs/live/run-references.md` is written at 1.2 and grows at 3.2, each in its step's commit.
- **Mark the source.** When a step closes a ledger item, append ` · closed <step>` to its heading or row in the design file, in the same commit.
- **Write the log** in the phase file: what holds, and the check that proved it. An off-plan decision goes to [Implementation_Notes](Implementation_Notes.md), an open finding to [Implementation_Issues](Implementation_Issues.md).
- **Code cites no plan.** `tests/runner/test_docs.py` refuses `I-<n>` and `.plans/` in code and tests.

## When something does not fit

- A named check fails, and the fix is inside the step's files and scope: fix it, and note it in the log.
- The fix is outside the step's scope, or would change a decision here: do not build it. Write an Implementation_Issues entry (what failed, the output, what it blocks), mark the step `blocked` in Progress, and go on with the steps it does not block.
- A test run fails or is interrupted: restore nothing, record the state, go on as above.
- Never resolve one by touching what the Never list holds.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | Name and place | `cli.run_ref(text) -> tuple[RunEntry, RunState, int \| None]`, beside `live_at`; `entry_of` is deleted and every caller moves in 1.1 | one resolver; the return shape stays, so callers do not change |
| R2 | The form, decided before the registry is read | in this order: `^\d+$` digits; `^(pid\|p):\d+$` a pid; `^id:(.+)$` an id; else text matching `[A-Za-z-]` an id; else refused with "a run is `N`, `pid:N` or `id:<tail>`". Whitespace is stripped first | Design § The resolver; `p12` falls to the last rule only if it holds a letter, so `p12` is caught by an explicit check first: `^(p\|pid)\d+$` is refused with the grammar |
| R3 | `running_at` | `running_at(ref: str, verb) -> int`: it calls `run_ref`, refuses a reference with no live number (an ended run: "`<id>` is <state>: it cannot be <verb> from here"), and its messages name `[N] <id>` | one rule wherever a run is named |
| R4 | `false` for the key | `_flag_value` accepts `False` for the dest `queued_to` and returns it; `config_flags` then sets `args.queued_to = False`, which `cmd_run` reads as none | the relaunch's "not this time" (R5) and the user's must parse |
| R5 | How a relaunch ignores the key | `relaunch_entry` appends `--set heimdall.run.queued-to=false` to `command` before `--queued-to after` is added (`cli.py:2251`); an explicit `--queued-to after` still wins, since the command line beats the file | one place serves `--resume`, `--again`, `--resume-queue` |
| R6 | A look passes over the key | in `cmd_run`, when `nothing_runs` and `args.queued_to` came from the file (its value is in `config_flags`' given list), `args.queued_to` is set to None and one line goes to stderr: `[heimdall.run] queued-to passed over: this command queues nothing`. A `--queued-to` typed with a look is refused as today (`cli.py:1060`) | Functional §2; the typed flag keeps today's refusal |
| R7 | The positional of `watch` and `stop` | a reference when it matches `^\d+$` or starts `pid:`, `p:` or `id:`; then a `configuration` beside it, `--file`, `--pid` or `-i` is refused. A config whose name is all digits is reached as `./<digits>`, and the refusal says so | Design § The positional |
| R8 | `--pid` | stays `type=int`; `--pid N` is handled as `run_ref(f"pid:{N}")` only where an entry is needed; `house.live_runs(..., pid)` keeps taking the int | the least change to a working option |
| R9 | The hint for digits that name nothing | when one id ends in the digits: `id:<digits> is the run <id>`. When several do: `id:<digits> matches N runs; name more of it`. When none: the live list, as `live_at` gives it today | keeps today's convenience without its guess |
| R10 | Two tail matches | refused, up to five ids listed, hint "name more of it" | Functional §1 |
| R11 | A paused run by `pid:` | refused: "a paused run has no worker: `heimdall runs` shows its `[N]`" | Design § pid |

## Always / Never

- **Always:** one resolver for every option that names a run; the index read once, at the job's start, and the target's id written into the worker's argv (`cli.py:1074`, unchanged).
- **Never:** a guess from a number's size or from what is live; a substring match; a key in a file that names any target but `queued-to`; a change to `runs.VERSION`, the registry's format, `wait_turn` or `heimdall cluster`.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | (log only) |
| 1.1 | done | 9bc9b5d |
| 1.2 | done | a8fa0f5 |
| 2.1 | done | 9617cd2 |
| 2.2 | done | a81a90f |
| 3.1 | done | b0b88da |
| 3.2 | done | 0d7d21f |
| 3.3 | done | (this commit) |

## The ledger

Every item of the source, and where it goes.

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | the form table | 1.1 |
| Functional §1 | every option takes every form | 1.2 (`runs`, `run --queued-to`), 2.1 (`watch`, `stop`) |
| Functional §1 | the positional of `watch` and `stop` | 2.1 |
| Functional §1 | the examples of the change | 1.1 (`--again 5322`, `--forget 1114`), 2.1 (`watch 2`) |
| Functional §1 | TAB offers the forms | 2.2 |
| Functional §2 | the key queues; refused when it names nothing; the flag wins | 3.1 |
| Functional §2 | `false` and `--set …=false` | 3.1 (R4) |
| Functional §2 | the look commands pass over it | 3.2 (R6; `check` and `status` need nothing, Found while planning) |
| Functional §2 | a relaunch never queues | 3.2 (R5) |
| Functional §2 | a sweep's first run queues | 3.1 (the flag's path, `queue_sweep`, unchanged) |
| Functional §2 | `heimdall cluster` never reads it | closed: `[heimdall.run]` is `run`'s own |
| Design § Overlaps | I-143, I-134, folder 03 | not in this round: 03 and I-143 call `run_ref` when built |
| Implementation § full suite | the fast and slow suites | 3.3 |
