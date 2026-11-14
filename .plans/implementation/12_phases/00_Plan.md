# Implementation round 12: two phases, configuration then execution

Status: planned 2026-11-14 against the code at `e6c695a`. Under way 2026-11-14: 1.2's ⏸ shown; the developer said go on and keep going (run through ⏸).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 12](../../design_plans/12_phases/00_Plan.md), its [Functional](../../design_plans/12_phases/Functional.md) (what the user sees; not restated here), [Design](../../design_plans/12_phases/Design.md) and [Implementation](../../design_plans/12_phases/Implementation.md). It builds on [round 11a](../11a_auto_serial/00_Plan.md) (`serials.choose`, `config/`) and comes before [round 11b](../11b_auto_serial/00_Plan.md) (the question, asked inside `configure`) and [round 03b](../03b_plot_jobs/00_Plan.md) (a plot job, configured by the same function: design P6's plot half is homed there). Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| S15–S18 | the question asked in configuration; no terminal; queued and swept configured first | answered 2026-11-14 |
| P1 | execution from the Run's `config/`, cards not checked again; a changed identity fails its point | answered 2026-11-14 |
| P2 | a covering set of card checks; the rest at a point's start; `find_work` memoised; under 3 s for 480 points | answered 2026-11-14 |
| P3 | the live entry written in configuration, taken over by the worker | answered 2026-11-14 |
| P4 | the words: phases `configuration` and `execution`; a tool's `phase` keeps its name | answered 2026-11-14 |
| P5 | `--resume-queue` | asked again; yes (2026-11-14): a lost run is relaunched from its Run's `config/`, what was configured, and never from today's configs |
| P6 | plot jobs and cluster follow the two phases | answered 2026-11-14 (plot jobs: round 03b) |
| A1 | approval of design plan 12 | yes (2026-11-14) |
| A2 | the 480-point configuration for the timing | yes (2026-11-14): round 11a's copy in `forge/scratch/11a/configs/`, reused, records empty |

**Assumptions that stand:**
1. No identity or seed changes: `card_checked` is a field of the plan, not of `identity_parts` (the golden test is in 1.2's check).
2. `--plan`, `--why` and `--show-config` stay configuration without writing.
3. `App_PythiaCheck` is built on the machine; nothing is rebuilt.
4. No work dir is written; the timing reads a scratch copy.

## Found while planning (verified at `e6c695a`)

- **P5 rests on a misread help line.** `--resume-queue`'s help says "a run that never began from its own command, against today's configs/" (`cli.py:291-293`); `resume_queue` (`:2339-2375`) relaunches a run that began **from its record's snapshot** (`from_snapshot=began`, `:2371`) and only one that never began from today's configs. P5's "configures again from today's configs" would change the began case, against P1's rule that a run executes what was configured. With this round every accepted run has its `config/` at configuration, so "never began" no longer means "no records". → P5 asked again, answered 2026-11-14: R8.
- **A sweep's queued members already get their entries from the client:** `queue_sweep` calls `runs.begin(run_id, {…, "queued": True})` (`cli.py:1186`); a single queued run and `background` do not (`runs.begin` at `:967` is the worker's). P3 extends the first to every path.
- **The worker's id is passed by environment**, `runs.ID_VAR` (`$HEIMDALL_RUN_ID`, `cli.py:1246-1247`), taken when it is free. → R4: `--configured <id>` is that id, and the worker takes over the entry the client began instead of refusing an id that is taken.
- **The tests the design names do not exist:** `tests/runner/test_tools.py` and `tests/integration/test_checks.py`. `check_cards` is tested in `tests/runner/test_plan.py`; cards in `tests/runner/test_cards_tools.py`.
- **`check_cards`'s memo** is `tools._CHECKED`, keyed by the tool, its executable's sha and the card's text (`tools.py:1607-1648`), with a disk cache in `.cache/<A>/checks/` when the run keeps `cache`. The covering set reduces calls; the memo is unchanged.
- **`find_work` is called from 29 lines** of `framework/runner/` (`grep -rn find_work framework/runner/*.py | wc -l`); one memo in `paths.py` covers them all.
- **`cmd_run`'s branches** are `cli.py:925-941`: `queue_run`, the `--detach` branch (`queue_sweep` or `background`), and the live branch (`queue_sweep` or `background` with `attach=True`); the in-process path falls through. `queue_run` and `queue_sweep` each plan to check (`:1071-1072`, `:1123-1128`).
- **A cluster submission** begins its entry on the login node already (`cluster.py:293`) and plans through `cmd_cluster` (`cli.py:1774`).

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | round 11a closed; the fast suite's counts; the 480-point timing before | round 11a | XS |
| 1 | [Fast configuration](P1_fast.md) | under 3 s for 480 points; a bad value refused in configuration; a bad combination fails its point | 0 | XS + S, 1.1–1.2 ⏸ |
| 2 | [`configure` and `commit`](P2_configure.md) | every path refuses a config error before a worker is spawned; the entry from configuration | 1 | M, 2.1 |
| 3 | [Execution from the records](P3_execute.md) | a queued run, its config edited after, runs what was queued; a changed identity fails its point | 2 | M, 3.1 |
| 4 | [`--resume-queue`, cluster](P4_rest.md) | each command's test; live doc; full suite | 3 | S, 4.1–4.3 |

Frontier: in order.

**Milestones.** ⏸ after 1.2: the 480-point timing, before and after, in this log; then stop (or, under a standing order to run through ⏸, go on).

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/phases.md` (`affects: run-flow, run-queue, live-runs, cluster, watching`), begun at 1.2.
- **Mark the source** with ` · closed <step>`.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- The timing is not under 3 s after 1.2: the step is still done if both checks hold; the figure and the cProfile's top ten go in Implementation_Issues; the round goes on.
- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | `find_work`'s memo | in `paths.py`, a module dict keyed by `(start or Path.cwd(), os.environ.get(WORK_VAR))`, cleared by `paths.forget_work()`; `tests/conftest.py`'s autouse fixture calls it (a test that changes directory or `HEIMDALL_WORK` needs no change) | Design Q1 |
| R2 | The covering set | `tools.covering_points(plans) -> list[PointPlan]`: greedy, the plan adding most unseen `(quantity, value tag)` pairs, ties to the lowest index, until every pair is seen; `build_plans` runs `check_cards` on those and sets `plan.card_checked = False` on the rest (`PointPlan.card_checked: bool = True`); stages (pre, post, combined) are always checked | Design Q1 |
| R3 | The rest, at a point's start | `execute.run_point` (`:641`), before its first tool: `card_checked` False → `check_cards`; a refusal fails the point with the checker's lines, cause `card`, and the run goes on | Design Q1 |
| R4 | `configure`, `commit` | new `framework/runner/configure.py`: `configure(args, errand, keys) -> list[Configured]` (`Configured`: the key, its `Planned`, the Run chosen, an answer slot for 11b, the run id), `commit(configured, *, queued_to=None) -> None` (11a's `config/` through `record.write_snapshot`, the entry by `runs.begin(id, fields)`, state `queued` or `live`); `cmd_run` calls `configure` before every branch, `commit` on every path but `--plan`, `--why`, `--show-config`; `queue_run`'s and `queue_sweep`'s own `build_plans` loops go; the worker's argv gains `--configured <id>` (suppressed in help); `configuring <A>/<E> · <key>: N point(s) … T s` and `configured: …` as Functional §1 | Design Q2; P3 |
| R5 | The worker's start | with `--configured <id>`: it takes the entry over (`runs` updates pid and log, never begins one); `_begun` (`cli.py:1085`) waits for the worker's pid in the entry | Design Q3 |
| R6 | Execution from the records | the worker loads the Run's snapshot as `heimdall run <A>/<E>/<R>` does (`_record_config`, `cli.py:2948`), plans with `check_cards` off (a `build_plans(…, check=False)`), and compares each identity with `config/<point>/point.toml`'s; a difference fails the point before any tool runs, cause `changed`, the line `inputs changed since configuration: heimdall run <config> configures it again`; `card_checked` is read from `point.toml` (11a's R3 gains the key, not in identity) | P1 |
| R7 | The in-process path | `configure` and `commit`, then execution in the same process from the plans in hand (no reload); a cluster job's points-only run unchanged | the in-process path needs no worker |
| R8 | `--resume-queue` | a lost run is relaunched from its Run's `config/` (`from_snapshot=True` for every run that has one, which after this round is every accepted run); the help's parenthetical removed; a run with no `config/` (made before this round and never begun) from its own command against today's configs, as now | P5 asked again |
| R9 | Cluster | `cmd_cluster` calls `configure` and `commit` before `cluster.submit` (`cluster.py:215`), its entry the one `commit` begins (the `runs.begin` at `cluster.py:293` goes); the jobs execute from the Run's records (R6) | P6 |

## Always / Never

- **Always:** every refusal, and 11b's question, before anything detaches or queues; one plan in configuration, one cheap one in execution.
- **Never:** a change to what an identity or seed hashes; a run that fails in configuration leaving an entry; `--plan` writing anything.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | (log only) |
| 1.1 | done | b6d9a6a |
| 1.2 | done ⏸ (shown; the developer said go on and keep going) | a91ad4d |
| 2.1 | done | a9e8607 |
| 3.1 | done | e9a166c |
| 4.1 | done | 5df7693 |
| 4.2 | done | (this commit) |
| 4.3 | not started | |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | `configuring … N s`, `configured:`, `--detach`, `--queued-to`, a sweep, `--plan` | 2.1 (R4) |
| Functional §2 | what configuration writes | 2.1 (R4); the removals: 11b |
| Functional §3 | from `config/`; unchecked points at their start; changed inputs | 3.1 (R6), 1.2 (R3) |
| Functional §4 | the target | 1.2 ⏸ |
| Design Q1 | memo; covering set | 1.1, 1.2 |
| Design Q2 | `configure`, `commit`, `--configured` | 2.1 |
| Design Q3 | execution; the entry | 3.1, 2.1 (R5) |
| Design Q4 | `--resume-queue` | 4.1 (R8) |
| Design Q4 | plot jobs | round 03b (its R15) |
| Design Q4 | cluster | 4.2 (R9) |
| Implementation 1.1–4.1 | | 1.1–4.3 |
