# 12 · Two phases: configuration, then execution

Stage 2, design plan. Source: the developer, 2026-11-14 (with 11's S16–S18), not in the audit. **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)). Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## The developer's design (2026-11-14)

Every command that makes something (`heimdall run`, `plot`, a sweep of runs, a queued run) has two phases:

| Phase | What it does | Where it runs | Its promise |
|---|---|---|---|
| **configuration** | reads and vets the config files; plans every point; chooses the Run (11's baseline match) and asks its question; writes the Run's records (`config/`) and the live entry | in the command typed, before anything detaches or queues | fast; nothing is run; any refusal comes here |
| **execution** | pre, points, post, plot, report: what was configured | the run's own process (its worker), one a run, which the registry coordinates | runs only what configuration accepted |

Queue, detach, dispatch, watch, stop, pause and resume act on execution. A sweep of runs is configured whole, every configuration, before the first executes (S18).

## Today, in the code

| Where | What happens |
|---|---|
| `cmd_run` on a terminal, or `--detach` (`cli.py:932-941`) | `background` spawns the worker **at once** (`cli.py:1250`); the worker loads the config, plans (`build_plans`, `:477`) and runs. A config error is found in the worker |
| `--queued-to` (`queue_run`, `:1055`) | plans once to check (`:1071-1072`), spawns the worker, which **plans again at its turn**, from the configs as they are then |
| a sweep of runs (`queue_sweep`, `:1116`) | plans every configuration to check (`:1123-1128`), then each worker plans its own again |
| the live entry | written by the worker, `runs.begin` (`cli.py:967`); the client waits for it (`_begun`, `:1085`) |
| `--plan` | configuration alone, printed, nothing written (checked in scratch: no file made) |

## Findings, checked

| # | Finding | Evidence |
|---|---|---|
| 1 | **Planning a large configuration is not fast.** A real study's 480-point configuration plans in **24.6 s** (`--plan`, from a scratch copy of its configs). Configurations of 9–10 points: 0.2–0.7 s | timed 2026-11-14, `taskset -c 0-5 nice -n 10` |
| 2 | **Of that, 22.6 s is `check_cards`** (`tools.py:1610`): 480 runs of the tool's card checker (`App_PythiaCheck`), 43 ms each. Its cache is keyed by the card's text, and every point's card differs, so it never hits | cProfile |
| 3 | **3.4 s is `paths.find_work`,** called 13 521 times (`paths.py:218`): the work dir is found again for every path | cProfile |
| 4 | **A queued run and a sweep plan twice:** once to check, once in the worker. A 480-point queued run costs ~25 s at submission and ~25 s at its turn | code |
| 5 | **A queued run runs the configs as they are at its turn, not as they were when queued**: an edit made meanwhile changes what it runs, and a config error is found at its turn | code (`queue_run` docstring: "a config error now, not at its turn" is checked once, then planned again) |

## Decisions

Answered 2026-11-14 (11's numbering):

| Id | Decision |
|---|---|
| S15 | The question of a Run with other points is asked in configuration, before anything detaches |
| S16 | **No terminal:** the question's answer defaults to **a new serial** (`n`). `--overwrite` asks for the other |
| S17 | **A queued run is configured before it is queued:** its configs processed, its Run chosen, its question asked, its records written; at its turn it executes that |
| S18 | **A sweep of runs is configured whole,** every configuration, then set up for execution |

Answered 2026-11-14, as recommended:

| Id | Decision |
|---|---|
| P1 | **What execution runs from:** the worker plans again from the Run's own `config/` (its snapshot, as `heimdall run <A>/<E>/<R>` does today) without checking cards again, and compares each point's identity with `config/<point>/point.toml`. A point whose identity differs (a binary rebuilt while queued) is not run: it is named, and the run fails it, `inputs changed since configuration: heimdall run <config> configures it again` |
| P2 | **Fast configuration:** cards are checked in configuration for a **covering set** of points, the fewest whose values include every value of every quantity (for 480 points, about as many as the largest quantity has values); every other point's card is checked in execution, at its start, before its tool runs. `find_work` is memoised per process. Target: a 480-point configuration in under 3 s |
| P3 | **The live entry is written in configuration** by the command typed, state `queued` or `live`, before the worker starts, and the worker takes it over by id (as `--resume` does with `HEIMDALL_RUN_ID`, `cli.py:1247`). A run that fails in configuration has no entry, as `--plan` has none |
| P4 | **The word.** The two are **phases**: `configuration` and `execution`. A tool's own `phase` (the second column of a tool's row in the watch view, from its status messages) keeps its name: it is a tool's, inside a point |
| P5 | **A queued run and today's configs:** since it executes what was configured, an edit after queuing does not reach it. `heimdall runs --resume-queue`, which today relaunches "against today's configs/" (`cli.py:286-288`), configures again from today's configs, as `--again` does from the snapshot |
| P6 | **`heimdall plot` (03) and `heimdall cluster`** follow the same two phases: a plot job configures (loads and checks its plot document, its sets, its lock's availability) before it detaches; a cluster submission is configuration on the login node and execution in Slurm, as it is now, and writes the same records |

## Vetting

| Change | Usefulness | Cost | Verdict |
|---|---|---|---|
| Configuration in the command typed, before detaching | high: every refusal and question comes while you are there | M: `background`, `queue_run`, `queue_sweep` call one `configure` first | **build** |
| Execution from the Run's records (P1) | high: a queued run runs what it was queued with; one plan in configuration, one cheap one in execution | M: the snapshot path exists | **build** |
| Fast configuration (P2) | high for large sweeps (24.6 s → under 3 s) | S–M | **build** |
| The entry in configuration (P3) | medium: `heimdall runs` lists a run from the moment it is accepted | S | **build** |

## Order and milestones

**Before 11's P3a** (the question needs configuration in the command typed), after 11's P1–P2 (the baseline and the Run's records). **Before 03's P5** (a plot job is configured, then detaches).

| Phase | What | Check | ⏸ |
|---|---|---|---|
| Q1 | `find_work` memoised; the covering set of card checks; the rest checked at a point's start | the 480-point configuration in scratch, timed, under 3 s; a bad line in one value is still refused in configuration | ⏸ the timing shown to the developer |
| Q2 | `configure()`: one function, used by the in-process path, `background`, `queue_run`, `queue_sweep` | a config error on a terminal run is refused before a worker is spawned | |
| Q3 | Execution from the Run's records (P1); the entry from configuration (P3) | a queued run, its config edited after queuing, runs what was queued; a rebuilt binary fails the point, named | |
| Q4 | `--resume-queue`, plot jobs, cluster (P5, P6) | each command's test | |

## Always / Never

- **Never** change what an identity or a seed hashes. The covering set changes when a card is checked, not what a point is.
- **Never** write into a real work dir; the timing used a copy of a real study's configs in `forge/scratch/`, its records empty.
- `--plan` stays configuration without writing.

## Progress

| Item | Status |
|---|---|
| findings 1–5 | checked 2026-11-14 |
| S15–S18 | answered |
| P1–P6 | answered 2026-11-14 |
