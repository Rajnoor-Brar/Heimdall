# Round 13: the safety net

Stage 3, for an agent that cannot ask. Written 2026-11-29 from the [wrap-up's design plan](../../design_plans/13_wrap_up/00_Plan.md), against `b86261e`. **Built only on the developer's order.**

## The gate

The design plan's answers bind this round. These apply:
- **Q5:** the dev tools go in a separate venv on the base's Python at `~/Himinbjorg/devtools/`, with its files and sizes named before fetching. The base and its lock are untouched.
- **Q16:** the six round records leave `Notes.md` in this round's first commit; the facts section stays.
- **Q2:** this round ends at its report, and its review is another session's.

**The second gate's assumptions that stand:**
- I-186 is built first;
- the free-space floor is a `machine.toml` key, default 1 GB;
- a queue lock per user is round 15's (I-197), not this round's.

**Assumptions written for this round** (each from the code, below):
1. **A pending queue ask is never replaced.** A writer that finds one refuses, as `jobqueue.prioritise` already does, naming the run, its ask, and "try again in 5 s". The one ask writer is `jobqueue.ask`, under `runs.queue_lock`.
2. **A watch socket belongs to a registry.** The hub's greeting gains `registry` (`runs.folder()`'s path), and `house_status.live_runs` keeps only greetings whose `registry` is this process's. A greeting with no `registry` (an older Heimdall) counts only when this process's registry is the default one.
3. **The dev venv** is `python -m venv --system-site-packages ~/Himinbjorg/devtools` on the base's Python. The suites still run on the base's `python`; `"$HEIMDALL_MACHINE/devtools/bin/python" -m pytest` runs them with jsonschema and xdist besides. Ruff and mypy run from `devtools/bin/`.
4. **A torn statistics pair is measured again.** A set's stamp (`inputs.sha256`) is removed before its files are rewritten and written last, and each file is written through `write_atomic`.

## Found while planning (at `b86261e`)

- **I-186:**
  - `runs.ask_queue` (`runs.py:608`) writes the ask file whole, with no look at what it holds.
  - `jobqueue.ask_dispatch`, `ask_cancel` and `ask_hold` (`jobqueue.py:14-29`) take no lock.
  - `queue_run` (`session_queue.py:122-135`) and `queue_sweep` (`:232-234`) write `behind` asks under the lock after `configuremod.commit`, so a refusal must come before the commit.
  - `stop_job`'s `ask_hold` (`cli_runs.py:58-59`) runs before the SIGINT, so a refusal there changes nothing.
- **I-198:** `cli._main` (`cli.py:409-439`) catches `HeimdallError` and `KeyboardInterrupt`, not `OSError`. `paths.watch_settings` (`paths.py:143-157`) is the pattern for a `machine.toml` table.
- **I-199:**
  - `stats/table.py:134`, `:139` write the csv and `statistics.json` in place;
  - `table.sidecar` (`:149-156`) refuses a csv with no sidecar as "format 1";
  - `measure.py:83` writes the stamp with `write_text`;
  - `plotdoc.write_across` (`plotdoc.py:752`) and `cluster.py:269, 280, 286` write in place.
- **I-129:**
  - on Linux the sockets are abstract (`events.py:58-66`), so no folder can scope them;
  - `hubs()` lists every `@heimdall-watch-*` (`:459-484`);
  - `live_runs` filters by uid only (`house_status.py:24-40`).
- **I-170:** besides `plot._paint_batch`, now UTF-8, these read text with no encoding on the same line:
  - `tools_check.py:132`, `image.py:78`, `image.py:123`, `runs.py:248`, `record.py:425`, `cluster.py:218`;
  - some may carry `encoding=` on the next line, so the check is by AST.
- **I-77:**
  - `NEEDS_VENV` (`test_shellrc.py:15`, `test_setup.py:189`, `:216`) asks for `$HEIMDALL_VENV/bin/activate`. A conda root has `$HEIMDALL_MACHINE/base/activate.sh` instead (`env/heimdall_env.sh:7`, `:231`).
  - 9 tests skip on it. Two more skip for no zsh and no ksh, which is right.
  - `test_the_old_way_is_apt_and_a_venv` (`test_stack_build.py:177`) asserts `"pixi" not in script`, which the root's path breaks.
  - `test_errand_file.py:274` needs jsonschema.
- **I-196:**
  - the golden file pins `identity_parts` only (`tests/runner/test_identity_golden.py`, `tests/golden/identity_parts.json`);
  - its parts hold masked binary hashes, so an identity's hex over the fixture is not stable, and a pin must be over fixed parts;
  - `wait_turn`'s two exits are `jobqueue.py:172-174` and `:185-187`;
  - the `SimpleNamespace` fakes are `tests/runner/test_plot.py:1234-1249`;
  - `test_gates_p1.values`' histogram and profile branches are `tests/integration/test_gates_p1.py:63-72`.
- **I-124:**
  - `derive.scan_value` (`framework/plot/figures/derive.py:125`): `entries` with and without a glob, `integral` and `mean` on a histogram and on an estimate;
  - `projection-y` (`derive.py:10`, `OPS`);
  - the sheet's three refusals (`plot.py:442-485`: a page "names no page drawn here", twice, and a layout `ValueError`).
  - None of them has a test (`grep scan_value tests` finds none).
- **I-164:**
  - `pytest.ini`'s `testpaths` is `tests/runner tests/integration`, so `python -m pytest -q -m 'not slow'` from the root is the fast suite with integration's unmarked tests (review A: 6.5 + 15.5 min);
  - `work.md:48` names no command.
- **I-178:** `test_the_runs_together_by_their_marks` (`tests/integration/test_plot_stage.py:1013`). It is deselected by the rounds' commands, not by config.
- **I-13:** no `pyproject.toml`. The Makefile's `test` runs `make all` first (`Makefile:61`); there is no `check` target.

## The execution map

| Phase | What | Issues | Verified when | Blocked by | Size |
|---|---|---|---|---|---|
| [P0](P0_notes.md) | Notes' round records out | Q16 | `test_docs` green | none | XS |
| [P1](P1_queue_asks.md) | no ask replaces a pending one | I-186, I-197's ask writer | the cancel-then-priority test passes; it fails on the old code | P0 | M |
| [P2](P2_disk.md) | a full disk said, a floor kept, writes whole | I-198, I-199 | ENOSPC is one line; the floor refuses; the writes are atomic | P0 | M |
| [P3](P3_scope.md) | tests see only their own | I-129, I-170, I-77 | a live user's run is not in a test's listing; the AST check holds; 9 skips run | P0 | M |
| [P4](P4_pins.md) | what no test pinned | I-196, I-124 | each pin fails on a mutant | P0 | M |
| [P5](P5_rules.md) | the suites named; the rewrite rules; the flaky test | I-164, I-183, I-178 | `work.md` reads so; I-178 fixed or blocked with its diff | P0 | S |
| [P6](P6_static.md) | dev tools, ruff, mypy, `make check` | I-13 | `make check` passes | P3 (the venv for jsonschema) | M |
| [P7](P7_order.md) | tests independent of their order | I-76 | the fast suite passes under `-n 4` | P6 | L, fog at its pickup |

P1 to P5 have no order among them but P0. Build them in the table's order. ⏸ **No pause** is marked: the round runs to its end (the developer's implementation-autonomy rule), and P7 may end `blocked` by the stop rule.

## How a step is done

1. Re-read the step's files at their current lines.
2. Write the test at its seam, and see it fail on the old code. Say how it failed in the step's log.
3. Change the code, then run the step's check, the exact command in its file.
4. Write or update the round's live doc in the same commit, when a reader's facts change: `docs/live/<slug>.md`, in `work.md`'s format. Each phase file names its doc.
5. One concern a commit, staged by path, with the trailer. Never push.
6. Write the step's log line: its date, its commit, what the check printed, and what was found.

Every pytest runs with the stack loaded and light, one session at a time: `source gjallarhorn.sh && taskset -c 0-5 nice -n 10 python -m pytest -q …`. Before each, `pgrep -af pytest` must be empty, since another session may be testing.

**The round's end:**
- run the fast suite from the root: `python -m pytest -q -m 'not slow'`, which holds integration's unmarked tests (P5's rule);
- then the slow suite, `-m slow`, alone;
- write both counts in Progress, and the round's one report.

## The stop rule

When a check fails outside its step's scope, or a step cannot meet its acceptance:
- write an entry in `Implementation_Issues.md`: the output, the step, and what it blocks;
- mark the step `blocked` in its log and in Progress;
- go on with the next step that does not depend on it.

Restore nothing after a failed or interrupted test run. Never weaken a test to pass. A decision the plan did not foresee is made by the plan's assumptions where they reach. Where they do not, the step is blocked: no guessing at the developer's mind.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| one ask writer | `jobqueue.ask(entry, word, **extra)` replaces `ask_dispatch`, `ask_cancel`, `ask_hold` and the direct `runs.ask_queue` calls | the three asks differ in a word (review E's D6), and one guarded writer is the fix for I-186 |
| a pending ask | refused, never queued behind | `prioritise` already refuses so (`jobqueue.py:76-79`); a 5 s retry is cheap; a second slot would change the file's format |
| sockets' scope | the greeting's `registry` | abstract sockets have no folder; the registry is what `conftest` already scopes (`HEIMDALL_RUNS`) |
| the floor | `[disk] free_gb` in `machine.toml`, default 1, `0` off; checked on the filesystems of the work dir's `records/`, `results/` and the registry | the design plan's assumption; a drawing writes `results/`, a run all three |
| a torn pair | the stamp out first, in last | `measure` keeps a set by its stamp, so a stamp left over a torn pair would keep it |
| the identity's pins | `identity()` and `seed_of` over fixed parts, not the fixture's | the fixture's parts hold binary hashes, masked in the golden file |

## Not yet specified

- **P7 is fog.** Which tests share state is found by running `-n 4` (P7.1), and the fix for each is designed from that list at the phase's pickup, within its Always and Never.

## Always / Never

- **Always:**
  - a test that fails on the old code first;
  - the live doc in the same commit;
  - stage by path;
  - light builds and one pytest at a time;
  - the dev tools' exact files and sizes written in P6's log before the fetch.
- **Never:**
  - push;
  - rebuild App_Pythia, App_yd2rt, a module program, Paint or a Rivet plugin;
  - change what an identity or seed hashes (P4 only pins them);
  - write a real work dir, or any Himinbjorg path but `devtools/` (P6) and the tests' `forge/scratch/`;
  - touch `tests/reference/`;
  - `git add -A`;
  - `make test`.

## The ledger

| Source item | Home |
|---|---|
| I-186 | P1 |
| I-197's one ask writer (`ask_dispatch`, `ask_cancel`, `ask_hold`) | P1; the rest of I-197 is round 15's |
| I-198 | P2 |
| I-199 | P2 |
| I-129 | P3 |
| I-170 | P3 |
| I-77 | P3 |
| I-196 | P4 |
| I-124 | P4 |
| I-164 | P5 |
| I-183 | P5 |
| I-178 | P5 |
| I-13 | P6 |
| I-76 | P7 |
| Q16, Notes' round records | P0 |

## Progress

| Phase | Status | Commits |
|---|---|---|
| P0 | done | `2f1f1f4` |
| P1 | done | `d5c3cec`, `6aebafa` |
| P2 | done | `eee3634`, `df0723b`, `0277753`, `69ba9c4` |
| P3 | done | `69e5d3e`, `3bd77d5`, `dca0dac`, `b26b0c1` |
| P4 | done | `2f56de5`, `9b17e9f`, `7fffe80`, `884597d` |
| P5 | done, P5.3 blocked (never failed in 5 + 5 runs) | `7c8b36a` |
| P6 | done | `82e4af7`, `85bc4fe`, `a593c8a`, `87b1077`, `cec6d2d`, `521e0d6` |
| P7 | done | `722eda2`, `fa8277c` |
| round end | done 2026-11-30, the slow suite's one failure older than the round (`Implementation_Issues.md`) | fast (root): 3184 passed, 3 skipped, 6 min 42 s · slow: 182 passed, 1 failed, 17 min 29 s |
