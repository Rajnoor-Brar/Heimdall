# Round 01: runs as chains, an assignment apart from its folder

Stage 3, for an agent that cannot ask. Written 2026-11-30 from the [config forms design plan](../../design_plans/14_config_forms/00_Plan.md), against `aa09b36`. It is the first of that plan's four rounds (01–04), built before the wrap-up's rounds 14–20 (Q1 as amended 2026-11-30). **Built only on the developer's order.**

## The gate

The design plan's answers bind this round. These apply:

- **Q11:** a run's id is its first attempt's id, with no UUID. `--resume` and `--again` both add an attempt. Old entries are chained when read, and `runs/` is never rewritten.
- **Q10:** `assignment` is optional, defaulting to the config's folder under `configs/`, and any other name is allowed.

**Assumptions written for this round** (each from the code, below):

1. **The chain's field is `chain`, not `run`.** `RunEntry.run` already holds the run's name (`runs.py:122`). Each entry gains `chain` (its run's id) and `attempt` (1, 2, …).
2. **The hand-over is an environment variable**, as the id's is: `HEIMDALL_CHAIN = "<chain> <attempt>"`, set by `relaunch_entry` beside `HEIMDALL_RUN_ID`.
3. **`id:<t>` naming a chain's id** names the chain's latest attempt. Any other attempt's id names that attempt. `--forget` and `--cancel` act on the attempt they name.
4. **A chain is pruned whole**, when its last attempt ended `KEEP_DAYS` ago.
5. **`heimdall ls <X>` keeps naming a folder**, and shows a row's assignment when it differs from the folder.

## Found while planning (at `aa09b36`)

- **The entry and its writers:** `RunEntry` is at `runs.py:95-158`. Entries are written by `runs.begin` (`:356`) and `take_over` (`:368`), and the field names a writer gives come from:
  - `configure.commit` (`configure.py:112`);
  - `session.py:116`;
  - `cli_plot.py:233`, `:257`;
  - `jobqueue.py:139`.
- **The id hand-over:** `relaunch_entry` (`cli_runs.py:177`) chooses `new`, sets `runs.ID_VAR` (`:204`), and for a resume `RESUMES_VAR` and `resumed_by` (`:223-225`). The id is popped at `session_queue.py:117`, `:293` and `cli_plot.py:229`. `cli.py:89` pops `RESUMES_VAR`.
- **`--again`** (`again_run`, `cli_runs.py:267`) calls `relaunch_entry(…, False)`, which writes no link.
- **The chain today:** `live_entries` walks `resumed_by` backwards for a resumed run's place (`house_status.py:157-173`). The history lists (`_listed`, `:384-422`) and `runs_rows` (`:425`) show each entry alone.
- **Pruning:** `runs.prune` (`:417`) removes each entry by its own end, so a chain's first attempt could go while its last stays.
- **References:** `session_jobs.run_ref` matches `id:<t>` by `x.id.endswith(text)` (`session_jobs.py:67-100`).
- **The assignment's one refusal** is `config._errand_table` (`config.py:216-218`). The schema has `[errand.assignment] required = true` (`framework/schema/run.toml:95`).
- **What reads `configs/<A>` as the assignment:**
  - `paths.ROOTS`' fallbacks for `master`, `import`, `card`, `filters` and `style_file` (`paths.py:602-611`), used when `resolve` is given no `folder`;
  - `house.config_names` (`house.py:56`), which globs `configs/<A>/*.toml`;
  - `config_imports._assignment_of` (`:258`), which already prefers the folder.
- **Work dir 1**, read only: 12 files in `eic2/`, `h1/` and `legacy/` name another assignment. They are the developer's and stay unwritten. After this round, `heimdall check` stops refusing them for that reason.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_run_chains.md) | a run as a chain of attempts | a pause, a resume and an `--again` list as one block of three attempts | none | M |
| [P2](P2_assignment.md) | an assignment apart from its folder | a file in `configs/x/` with `assignment = "y"` plans into `records/y/` | none | S |

P1 and P2 are independent. Build them in the table's order. ⏸ **No pause** is marked: the round runs to its end.

## How a step is done

1. Re-read the step's files at their current lines. Round 13's cleanup may have moved them.
2. Write the test at its seam, and see it fail on the old code. Say how it failed in the step's log.
3. Change the code, then run the step's check: the exact command in its file.
4. Write or update the round's live doc in the same commit, in `work.md`'s format. A decision note takes the next free V id when it is committed (`grep -rhoE '\bV[0-9]{3}\b' docs framework .plans | sort -u | tail -1`; V446 at writing).
5. A key's type, default and text change only in `framework/schema/`. Then `heimdall build --framework docs` regenerates `reference/`.
6. One concern a commit, staged by path, with the trailer. Never push.
7. Write the step's log line: its date, its commit, what the check printed, and what was found.

Every pytest runs with the stack loaded and light, one session at a time: `source gjallarhorn.sh && taskset -c 0-5 nice -n 10 python -m pytest -q …`. Before each, `pgrep -af pytest` must be empty.

**The round's end:**
- run the fast suite from the root, `python -m pytest -q -m 'not slow'`;
- then the slow suite, `-m slow`, alone;
- write both counts in Progress, and the round's one report.

## The stop rule

When a check fails outside its step's scope, or a step cannot meet its acceptance:
- write an entry in `Implementation_Issues.md`: the output, the step, and what it blocks;
- mark the step `blocked` in its log and in Progress;
- go on with the next step that does not depend on it.

Restore nothing after a failed or interrupted test run. Never weaken a test to pass. A decision the plan did not foresee is made by the assumptions where they reach. Where they do not, the step is blocked.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| the chain's key | `chain` and `attempt` on each entry | `run` is taken by the run's name |
| the hand-over | `HEIMDALL_CHAIN`, popped where `HEIMDALL_RUN_ID` is | the id already travels so; no entry is written by the relauncher before its worker begins |
| an old entry | chained by `resumed_by` when read; an old `--again` is a chain of its own | `runs/` is live state, never rewritten |
| `--5` | counts runs (chains), not attempts | a history list is a list of runs |
| the default assignment | the file's folder, for a file directly under `configs/<folder>/` | the same rule `_assignment_of` uses for bare paths |

## Always / Never

- **Always:**
  - a test that fails on the old code first;
  - the live doc in the same commit;
  - stage by path;
  - one pytest at a time.
- **Never:**
  - push;
  - rewrite `runs/` or any live Himinbjorg file;
  - write a real work dir;
  - change what an identity or seed hashes;
  - `git add -A`;
  - `make test`.

## The ledger

| Source item | Home |
|---|---|
| design plan P1 (suggestion 8), its Shape and its open question | P1.1–P1.4 |
| design plan P2 (suggestion 6) | P2.1–P2.3 |
| I-181's "configurations … name another assignment" | P2: no longer refused; I-181's line corrected at the close |

## Progress

- 2026-11-30: written, not started.
- 2026-11-30: built, P1 and P2 (a08c416, b087d4d, fbc04ef, 526630a, f9fb6c7, 459f69a). Fast suite: 3197 passed, 2 failed (test_sizes, a flaky prune tail), both fixed and their reruns passing. Slow suite: 170 passed, 13 failed, every failure a config load in a subprocess reading round 03's code half-written in the tree during the run (`'list' object has no attribute 'read_bundles'`); the 13, rerun on a still tree with round 02 committed, pass (with test_library_share: 15 passed). Lesson: no framework edit while a slow suite runs. Closed but for the round-wide review.
